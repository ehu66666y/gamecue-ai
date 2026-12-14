"""Offline CLI checks. No upstream, credentials, model or editor required."""
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/gamecue_review"))
import record  # noqa: E402


def sample():
    return {"id": 39, "lang": "zh", "world": "invented study", "text": "看一下深绿色的书签。",
            "choices": [{"id": "c1", "label": "查看绿色书签", "rank": 2, "kind": "inspect"},
                        {"id": "c2", "label": "查看灰色书签", "rank": 1, "kind": "inspect"}]}


class Recording(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.prompts = root / "input.jsonl"
        self.out = root / "run.jsonl"
        self.prompts.write_bytes(record.encode(sample()) + b"\n")
        self.token = secrets.token_hex(32)
        self.enterContext(patch.dict(os.environ, {record.TOKEN_NAME: self.token}))
        self.connect = self.enterContext(patch.object(record.http.client, "HTTPConnection"))
        self.settings = ["--expect", "gguf", "--port", "40100", "--allow-calls", "1", "--out", str(self.out)]

    def invoke(self, flags, status=0):
        with patch.object(sys, "argv", ["record.py", str(self.prompts), "--arm", "candidate", *flags]), \
                redirect_stderr(StringIO()) as err, redirect_stdout(StringIO()) as out:
            self.assertEqual(record.main(), status)
        text = err.getvalue() + out.getvalue()
        for value in (self.token, str(self.prompts), sample()["world"], sample()["text"]):
            self.assertNotIn(value, text)
        if self.out.is_file():
            self.assertNotIn(self.token, self.out.read_text("utf8"))
        return text

    @contextmanager
    def reply(self, **updates):
        def post(port, token, message, limit_ms):
            self.assertEqual((port, token, limit_ms), (40100, self.token, 4000))
            request = json.loads(message)
            self.assertEqual(set(request), {"id", "revision", "lang", "text", "deadlineMs", "choices"})
            self.assertNotIn(self.token.encode(), message)
            self.assertEqual(request["revision"], 1)
            answer = dict(id=request["id"], revision=1, decision="preview", choiceId="c2",
                          source="gguf", reason="ok")
            return {**answer, **updates}
        with patch.object(record, "call", side_effect=post) as probe:
            yield probe

    def test_default_cannot_dial(self):
        self.assertEqual(json.loads(self.invoke(["--port", "40100", "--rotate"]))["calls"], 0)
        self.assertFalse(self.out.exists())
        self.connect.assert_not_called()

    def test_bad_flags_cannot_echo_private_values(self):
        for flags in (["--token", self.token], ["--port", self.token], ["--expect", self.token]):
            self.invoke(flags, 2)
        self.connect.assert_not_called()

    def test_accept_only_unencoded_utf8_json(self):
        response = self.connect.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"ok":true}'
        headers = {"Cache-Control": "no-store"}
        response.getheader.side_effect = headers.get
        for mime in ("application/json", 'Application/JSON; charset="utf-8"', "application/json; Charset = UTF-8"):
            headers["Content-Type"] = mime
            self.assertEqual(record.call(40100, self.token, b"{}", 200), {"ok": True})
        for mime in ("text/html", "application/json; charset=latin1", "application/json; profile=x",
                     "application/json, application/json", "application/json; charset=utf-8; charset=utf-8"):
            headers["Content-Type"] = mime
            with self.assertRaises(ValueError):
                record.call(40100, self.token, b"{}", 200)
        headers.update({"Content-Type": "application/json", "Content-Encoding": "gzip"})
        with self.assertRaises(ValueError):
            record.call(40100, self.token, b"{}", 200)

    def test_count_capability_preflight_and_collision(self):
        for flags in (["--allow-calls", "1"], [*self.settings, "--per-minute", "61"],
                      [*self.settings, "--deadline-ms", "0"], [*self.settings, "--allow-calls", "2"]):
            self.invoke(flags, 2)
        with patch.dict(os.environ, {record.TOKEN_NAME: "f" * 64}):
            self.invoke(self.settings, 2)
        for other in ({"id": 40, "text": self.token}, {"id": 40, "world": [1]}, {"id": 39}):
            self.prompts.write_bytes(record.encode(sample()) + b"\n" + record.encode({**sample(), **other}) + b"\n")
            self.invoke([*self.settings, "--allow-calls", "2"], 2)
        self.assertFalse(self.out.exists())
        self.prompts.write_bytes(record.encode(sample()) + b"\n")
        self.out.write_bytes(b"existing")
        self.invoke(self.settings, 2)
        self.assertEqual(self.out.read_bytes(), b"existing")
        self.connect.assert_not_called()

    def test_rotated_reply_restores_identity(self):
        with self.reply() as probe:
            self.invoke([*self.settings, "--rotate"])
        choices = json.loads(probe.call_args.args[2])["choices"]
        self.assertEqual([(c["id"], c["rank"], c["label"]) for c in choices],
                         [("c1", 1, "查看灰色书签"), ("c2", 2, "查看绿色书签")])
        saved = json.loads(self.out.read_bytes())
        self.assertEqual(saved["result"]["choiceId"], "c1")
        self.assertTrue(saved["rotated"])
        self.assertEqual(saved["promptSha256"], record.qualify.prompt_digest(sample()))
        self.assertNotIn("world", saved)
        self.assertNotIn("text", saved)

    def test_wrong_source_or_id_aborts_without_echoing_the_reply(self):
        for n, fields in enumerate([dict(source="remote"), dict(source="lan"), dict(revision=True),
                                    dict(choiceId="c3"), dict(extra=self.token), dict(id="stale")]):
            with self.subTest(number=n), self.reply(**fields) as probe:
                self.out = self.prompts.with_name(f"failed-{n}.jsonl")
                self.invoke([*self.settings[:-1], str(self.out)], 2)
                probe.assert_called_once()
                self.assertEqual(self.out.read_bytes(), b"")

    def test_elapsed_budget_includes_return_path(self):
        with self.reply(), patch.object(record.time, "monotonic_ns", side_effect=[0, 4_000_001_000]):
            self.invoke(self.settings)
        saved = json.loads(self.out.read_bytes())
        self.assertEqual(saved["result"], dict(source="local", reason="timeout", decision="abstain"))
        self.assertEqual(saved["us"], 4_000_001)

    def test_only_local_endpoint_no_redirect_or_duplicate_keys(self):
        response = self.connect.return_value.getresponse.return_value
        response.status = 302
        with self.assertRaises(ValueError):
            record.call(40100, self.token, b"{}", 4000)
        self.connect.assert_called_once_with("127.0.0.1", 40100, timeout=5.0)
        self.connect.return_value.close.assert_called_once()
        response.status = 200
        headers = {"Content-Type": "application/json", "Cache-Control": "no-store"}
        response.getheader.side_effect = headers.get
        response.read.return_value = b'{"id":1,"id":2}'
        with self.assertRaises(ValueError):
            record.call(40100, self.token, b"{}", 4000)


if __name__ == "__main__":
    unittest.main()
