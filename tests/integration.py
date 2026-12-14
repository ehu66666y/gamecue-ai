"""Real CLI and Kestrel processes, with a loopback HTTP fixture instead of a model.

Run from any directory after 'dotnet build GameCueAI.sln -c Release'.
"""
import asyncio
import contextlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/python"))
from game_ai import run_cue

BRIDGE = ROOT / "src/LSM.GameAI.Bridge/bin/Release/net10.0/LSM.GameAI.Bridge.dll"
CLI = ROOT / "tools/GameAI.Cli/bin/Release/net10.0/GameAI.Cli.dll"
PACK = ROOT / "packages/com.lsm.gameai/Samples~/Harbor/harbor.json"
CUES = json.loads(PACK.read_text(encoding="utf-8"))["cues"]
LINE, CHOICE = CUES[0], CUES[3]
INTENT_FILE = ROOT / "examples/pocket/intent.json"
INTENT = json.loads(INTENT_FILE.read_text(encoding="utf-8"))["cues"][0]
HOST = "127.0.0.1"
EDGE = ROOT / "godot/data/edge"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def free_port():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def send(port, path="/v1/run", data=None, headers=None):
    with contextlib.closing(http.client.HTTPConnection(HOST, port, timeout=6)) as conn:
        request_headers = {"Content-Type": "application/json", **(headers or {})}
        body = json.dumps(data).encode() if isinstance(data, dict) else data
        conn.request("GET" if data is None else "POST", path, body, request_headers)
        res = conn.getresponse()
        raw = res.read()
        return res.status, json.loads(raw) if raw and res.status == 200 else raw


def cli(*args):
    return subprocess.run(["dotnet", CLI, *args], cwd=ROOT, capture_output=True,
                          encoding="utf-8", timeout=15, creationflags=FLAGS)


@contextlib.contextmanager
def bridge(*args, token=None):
    port = free_port()
    env = dict(os.environ)
    env.pop("GAMEAI_TOKEN", None)
    if token:
        env["GAMEAI_TOKEN"] = token
    env["ASPNETCORE_URLS"] = "http://127.0.0.1:0"
    process = subprocess.Popen(["dotnet", BRIDGE, "--port", str(port), *args],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               cwd=ROOT, env=env, creationflags=FLAGS)
    try:
        for _ in range(150):
            if process.poll() is not None:
                raise RuntimeError(process.stdout.read().decode(errors="replace"))
            try:
                if send(port, "/v1/health")[0] in (200, 401):
                    break
            except OSError:
                pass
            time.sleep(0.05)
        else:
            raise TimeoutError("Bridge did not start")
        yield port
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=6)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        process.stdout.close()


class Fixture(BaseHTTPRequestHandler):
    # The CLI sends sequential calls through one HttpClient. Frame every response
    # so the connection can stay open instead of racing a close after each cue.
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def handle_one_request(self):
        # A terminated bridge can reset an idle keep-alive socket instead of
        # sending EOF. Only treat that as normal between completed requests.
        idle = not self.close_connection
        self.raw_requestline = b""
        try:
            super().handle_one_request()
        except ConnectionResetError:
            if not idle or self.raw_requestline:
                raise
            self.close_connection = True

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, body))
        mode = self.server.mode
        status = 200
        if mode == "redirect":
            self.send_response(307)
            self.send_header("Location", f"http://{HOST}:{self.server.server_port}/trap")
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        if mode == "slow":
            self.server.entered.set()
            self.server.release.wait(timeout=5)
        if mode in ("error", "error_once"):
            status = 503
            if mode == "error_once":
                self.server.mode = "ok"
        message = {"role": "assistant", "content": self.server.reply}
        if mode == "tools":
            message["tool_calls"] = [{"name": "unsupported"}]
        if mode == "large":
            message["content"] = "x" * 70000
        reason = "length" if mode == "cut" else "stop"
        raw = json.dumps({"choices": [{"message": message, "finish_reason": reason}]}).encode()
        if self.path == "/v1/media/generate":
            result = {"id": body["id"], "kind": body["kind"], "assetId": self.server.reply}
            if mode == "wrong":
                result["id"] = "previous.job"
            if mode == "extra":
                result["url"] = "file:///unexpected"
            if mode == "large":
                result["assetId"] = "x" * 5000
            raw = json.dumps(result).encode()
        if self.path == "/v1/embeddings":
            vectors = [[1, 0], [1, 0], [0, 1], [-1, 0], [0, -1]] + [[0, 1]] * 28
            if mode == "tie":
                vectors[0] = [1, 1]
            if mode == "fare":
                vectors[0] = [0, 1]
            items = [{"index": 0 if mode == "duplicate" else i, "embedding": vectors[i]}
                     for i in range(len(body["input"]))]
            raw = json.dumps({"data": items[::-1]}).encode()
        if mode == "malformed":
            raw = b"{"
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        if mode in ("slow", "large"):
            # The client can abandon these responses before reading the body.
            self.send_header("Connection", "close")
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(raw)


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer((HOST, 0), Fixture)
        cls.server.entered = threading.Event()
        cls.server.release = threading.Event()
        cls.addClassCleanup(cls.server.server_close)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.args = ["--model", "test-local", "--upstream-port", str(cls.server.server_port)]
        cls.offline = cls.enterClassContext(bridge())
        cls.local = cls.enterClassContext(bridge(*cls.args))

    def setUp(self):
        self.server.calls = []
        self.server.mode = "ok"
        self.server.reply = "船随潮走。"

    def test_local_gameplay_and_tools(self):
        packs = []
        for suffix in ("", ".en"):
            pack = EDGE / ("gameplay" + suffix + ".json")
            self.assertEqual(cli("validate", pack).returncode, 0)
            played = cli("play", pack)
            self.assertEqual(played.returncode, 0, played.stderr)
            replies = [json.loads(line) for line in played.stdout.splitlines()]
            self.assertEqual(len(replies), 7)
            self.assertTrue(all(item["tier"] == "offline" for item in replies))
            packs.append([item["id"] for item in replies])
        self.assertEqual(*packs)
        for file, verb, key, value in [("control","control","action","stop"), ("image","media","assetId","postcard.dusk"),
                                       ("video","media","assetId","loop.dusk"), ("search","search","matches",[])]:
            with self.subTest(file=file):
                path = EDGE / (file + ".json")
                data = json.loads(path.read_text("utf-8"))
                result = cli(verb, path)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)[key], value)
                self.assertEqual(send(self.offline, "/v1/" + verb, data)[1][key], value)
                self.assertEqual(send(self.offline, "/v1/" + verb, dict(data, unknown=1))[0], 400)
        self.assertFalse(send(self.offline, "/v1/health")[1]["mediaConfigured"])
        self.assertEqual(self.server.calls, [])

    def test_action_and_search_keep_control_in_the_game(self):
        port = str(self.server.server_port)
        route = json.loads((EDGE / "control.json").read_text("utf-8"))
        bag = json.loads((EDGE / "search.json").read_text("utf-8"))
        with bridge("--tier", "generate", "--upstream-port", port, "--embed-port", port) as local:
            stopped = send(local, "/v1/control", dict(route, input="别带我去码头"))[1]
            self.assertEqual((stopped["action"], stopped["reason"]), ("stop", "halted"))
            self.assertEqual(self.server.calls, [])
            self.server.reply = "unsupported"
            answer = send(local, "/v1/control", route)[1]
            self.assertEqual((answer["action"], answer["tier"], answer["generationFailure"]),
                             ("walk", "intent", "invalidOutput"))
            self.assertNotIn("dock_end", str(self.server.calls))
            self.assertEqual(send(local, "/v1/search", bag)[1]["matches"], ["umbrella"])
            large = dict(bag, entries=[dict(id=f"k{i}", label=f"name{i}") for i in range(32)], limit=8)
            self.server.calls.clear()
            self.assertEqual(send(local, "/v1/search", large)[1]["matches"], ["k0", "k8", "k16", "k24"])
            self.assertEqual([len(body["input"]) for _, body in self.server.calls], [9] * 4)
            self.assertEqual(send(local, "/v1/search", large)[1]["tier"], "intent")
            self.assertEqual(len(self.server.calls[-1][1]["input"]), 1)
            last = len(self.server.calls)
            self.assertEqual(send(local, "/v1/control", dict(route, fallback="pier"))[0], 400)
            self.assertEqual(send(local, "/v1/search", dict(bag, limit=9))[0], 400)
            reply = send(local, "/v1/search", dict(bag, input="船票"), {"X-GameCue-Tier": "offline"})[1]
            self.assertEqual(reply["matches"], ["ticket"])
            self.assertEqual(last, len(self.server.calls))

    def test_control_release_check(self):
        args = ("check-control", EDGE / "control.json", EDGE / "checks.json")
        baseline = cli(*args, "--tier", "offline")
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        self.assertEqual(json.loads(baseline.stdout)["halted"], 5)
        # This provider always selects the first entry. It must fail the directional checks.
        failed = cli(*args, "--tier", "intent", "--embed-port", str(self.server.server_port))
        self.assertEqual(failed.returncode, 3, failed.stderr)
        report = json.loads(failed.stdout)
        self.assertEqual((report["modelHits"], report["wrongActions"], report["halted"]), (5, 3, 5))
        self.assertNotIn("回到岸边", failed.stdout)
        self.assertEqual(len(self.server.calls), 5)
        self.assertEqual(cli(*args, "--tier", "auto").returncode, 2)

    def test_game_owned_media_adapter(self):
        args = ["--media-port", str(self.server.server_port)]
        self.server.reply = "render.42"
        clip = json.loads((EDGE / "video.json").read_text("utf-8"))
        with bridge(*args) as port:
            self.assertTrue(send(port, "/v1/health")[1]["mediaConfigured"])
            self.assertEqual(send(port, "/v1/media", clip, {"X-GameCue-Tier":"intent"})[1]["reason"], "offline")
            self.assertEqual(send(port, "/v1/media", dict(clip, frames=361))[0], 400)
            self.assertEqual(send(port, "/v1/media", clip)[1]["assetId"], "render.42")
            self.assertEqual(self.server.calls, [("/v1/media/generate", {k:v for k,v in clip.items() if k != "fallbackAssetId"})])
            result = cli("media", EDGE / "image.json", *args)
            self.assertEqual(json.loads(result.stdout)["assetId"], "render.42")
            for mode in ("wrong", "extra", "large", "redirect", "malformed", "error"):
                self.server.mode = mode
                reply = send(port, "/v1/media", clip)[1]
                self.assertEqual((reply["assetId"], reply["source"]), ("loop.dusk", "fallback"), mode)
            self.assertNotIn("/trap", [p for p, _ in self.server.calls])
        self.assertEqual(cli("media", EDGE / "image.json", "--media-timeout-ms", "0").returncode, 2)

    def test_three_tiers_aliases_and_replacement(self):
        pack = ROOT / "godot/data/ferry.json"
        cue = json.loads(pack.read_text(encoding="utf-8"))["cues"][0]
        port_args = ["--embed-port", str(self.server.server_port)]
        all_args = ["--upstream-port", str(self.server.server_port), *port_args]
        run = cli("play", pack, "--tier", "intent", *port_args)
        self.assertEqual(json.loads(run.stdout)["routeId"], "time")
        self.assertEqual(self.server.calls[-1][1]["model"], "game-intent")
        run = cli("play", pack, "--tier", "generate", *all_args)
        self.assertEqual(json.loads(run.stdout)["tier"], "generate")
        self.assertEqual(self.server.calls[-1][1]["model"], "game-chat")
        with bridge("--model", "different-chat", "--embed-model", "different-intent", *all_args) as port:
            self.server.reply = "<think>unsafe</think>"
            reply = send(port, data=cue)[1]
            self.assertEqual((reply["tier"], reply["generationFailure"]), ("intent", "invalidOutput"))
            self.assertEqual(reply["text"], cue["routes"][0]["text"])
            self.assertEqual([x[1]["model"] for x in self.server.calls[-2:]], ["different-chat", "different-intent"])
            self.assertNotIn(cue["routes"][0]["text"], str(self.server.calls[-2]))
            before = len(self.server.calls)
            reply = send(port, data=cue, headers={"X-GameCue-Tier": "offline"})[1]
            self.assertEqual((reply["tier"], reply["text"]), ("offline", cue["fallback"]))
            self.assertEqual(len(self.server.calls), before)
            self.server.mode = "tie"
            reply = send(port, data=cue, headers={"X-GameCue-Tier": "intent"})[1]
            self.assertEqual((reply["tier"], reply["reason"]), ("offline", "lowConfidence"))
            self.assertEqual(len(self.server.calls), before + 1)
            self.assertEqual(send(port, data=cue, headers={"X-GameCue-Tier": "invalid"})[0], 400)

    def test_offline_and_no_network(self):
        code, health = send(self.offline, "/v1/health")
        self.assertEqual((code, health), (200, dict(version=1, mode="offline", tier="offline", profile="pocket",
                                                    chatConfigured=False, embeddingConfigured=False, mediaConfigured=False,
                                                    upstreamChecked=False)))
        for cue in CUES:
            code, reply = send(self.offline, data=cue)
            self.assertEqual((code, reply["source"], reply["reason"]), (200, "fallback", "offline"))
            self.assertEqual(reply["choiceId"] or reply["text"], cue["fallback"])
        self.assertEqual(self.server.calls, [])

    def test_openai_contract(self):
        code, reply = send(self.local, data=LINE)
        self.assertEqual((code, reply["source"], reply["text"]), (200, "model", self.server.reply))
        path, sent = self.server.calls[0]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(sent["model"], "test-local")
        self.assertEqual([m["role"] for m in sent["messages"]], ["system", "user"])
        self.assertIn(LINE["input"], sent["messages"][1]["content"])
        self.assertNotIn(LINE["fallback"], str(sent))
        self.assertEqual((sent["max_tokens"], sent["stream"]), (48, False))
        self.server.reply = "store"
        reply = send(self.local, data=CHOICE)[1]
        self.assertIsNone(reply["text"])
        self.assertEqual(reply["choiceId"], "store")
        self.server.reply = "store()"
        reply = send(self.local, data=CHOICE)[1]
        self.assertEqual((reply["choiceId"], reply["reason"]), ("cover", "invalidOutput"))

    def test_embeddings_do_not_require_generation_and_respect_indices(self):
        args = ["--embed-model", "test-embeddings", "--embed-port", str(self.server.server_port)]
        with bridge(*args) as port:
            health = send(port, "/v1/health")[1]
            self.assertFalse(health["chatConfigured"])
            self.assertTrue(health["embeddingConfigured"])
            reply = asyncio.run(run_cue(INTENT, port))
            self.assertEqual((reply["choiceId"], reply["reason"]), ("schedule", "ok"))
            path, body = self.server.calls[0]
            self.assertEqual(path, "/v1/embeddings")
            self.assertEqual(body["encoding_format"], "float")
            self.assertEqual(body["input"], [INTENT["input"]] + [o["label"] for o in INTENT["options"]])
            self.server.mode = "fare"
            ask = {**INTENT, "input": "多少铜钱？"}
            self.assertEqual(send(port, data=ask)[1]["choiceId"], "fare")
            self.assertEqual(self.server.calls[1][1]["input"], [ask["input"]])
            self.server.mode = "tie"
            reply = send(port, data=INTENT)[1]
            self.assertEqual((reply["reason"], reply["choiceId"]), ("lowConfidence", "clarify"))
            self.assertEqual(send(port, data=LINE)[1]["reason"], "offline")
        self.server.mode = "duplicate"
        with bridge(*args) as port:
            self.assertEqual(send(port, data=INTENT)[1]["reason"], "backendError")
        self.server.mode = "ok"
        result = cli("play", INTENT_FILE, *args)
        self.assertEqual(json.loads(result.stdout)["choiceId"], "schedule")
        self.assertEqual(cli("bake", INTENT_FILE, "test.draft.json", *self.args).returncode, 2)

    def test_no_redirect_and_bad_upstream(self):
        for mode in ("redirect", "error", "malformed", "large", "cut", "tools"):
            with self.subTest(mode=mode):
                self.server.mode = mode
                before = len(self.server.calls)
                code, reply = send(self.local, data=LINE)
                self.assertEqual((code, reply["text"]), (200, LINE["fallback"]))
                self.assertEqual(reply["reason"], "invalidOutput" if mode in ("cut", "tools") else "backendError")
                self.assertEqual(len(self.server.calls), before + 1)

    def test_loopback_guards_and_input_limits(self):
        for key, value in [("Host", "external.invalid"), ("Origin", "https://external.invalid"),
                           ("Sec-Fetch-Site", "cross-site")]:
            self.assertEqual(send(self.local, data=LINE, headers={key: value})[0], 403)
        self.assertEqual(send(self.local, data=LINE, headers={"Content-Type": "text/plain"})[0], 415)
        for invalid in (b"{", b"null", {**LINE, "typo": 1}, {**CHOICE, "fallback": "unknown"},
                        {**LINE, "input": "x" * 1025}, {**LINE, "kind": "unknown"}):
            self.assertEqual(send(self.local, data=invalid)[0], 400)
        self.assertEqual(send(self.local, data=b" " * 33000)[0], 413)
        self.assertEqual(self.server.calls, [])

    def test_overlap_and_timeout(self):
        self.server.mode = "slow"
        self.server.entered.clear()
        self.server.release.clear()
        results = []
        thread = threading.Thread(target=lambda: results.append(send(self.local, data=LINE)))
        thread.start()
        try:
            self.assertTrue(self.server.entered.wait(timeout=2))
            self.assertEqual(send(self.local, data=LINE)[1]["reason"], "busy")
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
            self.assertEqual(results[0][1]["reason"], "timeout")
            self.assertEqual(len(self.server.calls), 1)
        finally:
            self.server.release.set()
            thread.join(timeout=6)

    def test_optional_token_and_python_client(self):
        token = secrets.token_hex(16)
        with bridge(*self.args, token=token) as port:
            self.assertEqual(send(port, data=LINE)[0], 401)
            self.assertEqual(send(port, "/v1/health")[0], 401)
            self.assertEqual(asyncio.run(run_cue(LINE, port, "wrong"))["reason"], "unavailable")
            self.assertEqual(asyncio.run(run_cue(LINE, port, token))["text"], self.server.reply)
        self.assertEqual(asyncio.run(run_cue(CHOICE, port))["choiceId"], CHOICE["fallback"])

    def test_cli_draft_is_reviewable_and_never_overwritten(self):
        self.assertEqual(cli("validate", PACK).returncode, 0)
        self.assertEqual(cli("play", PACK).returncode, 0)
        original = PACK.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "harbor.draft.json"
            run = cli("bake", PACK, draft, *self.args)
            self.assertEqual(run.returncode, 0, f"{run.stderr}Fixture calls: {len(self.server.calls)}")
            self.assertEqual([json.loads(line)["reason"] for line in run.stdout.splitlines()], ["ok"] * 5)
            result = json.loads(draft.read_text(encoding="utf-8"))["cues"]
            self.assertEqual(len(result), len(CUES))
            self.assertEqual(len(self.server.calls), 5)
            for before, after in zip(CUES, result):
                if before["kind"] == "choice":
                    self.assertEqual(after["fallback"], before["fallback"])
                    self.assertEqual(after["options"], before["options"])
                else:
                    self.assertEqual(after["fallback"], self.server.reply)
            saved = draft.read_bytes()
            self.assertEqual(cli("validate", draft).returncode, 0)
            self.assertEqual(cli("bake", PACK, draft, *self.args).returncode, 2)
            self.assertEqual(draft.read_bytes(), saved)
            self.assertEqual(PACK.read_bytes(), original)
            self.assertEqual(len(self.server.calls), 5)  # Existing drafts fail before generation.
            failed = Path(tmp) / "failed.draft.json"
            self.server.mode = "error"
            rejected = cli("bake", PACK, failed, *self.args)
            self.assertEqual(rejected.returncode, 3)
            self.assertEqual(len(self.server.calls), 10)
            self.assertEqual([json.loads(line)["reason"] for line in rejected.stdout.splitlines()],
                             ["backendError"] * 5)
            self.assertIn('{"backendError":5}', rejected.stderr)
            for private in (LINE["id"], LINE["input"], LINE["fallback"], self.server.reply):
                self.assertNotIn(private, rejected.stderr)
            self.assertFalse(failed.exists())
            # A single failed cue must still block a partial draft, without retries.
            self.server.mode = "error_once"
            partial = cli("bake", PACK, failed, *self.args)
            self.assertEqual(partial.returncode, 3)
            self.assertEqual(len(self.server.calls), 15)
            self.assertEqual([json.loads(line)["reason"] for line in partial.stdout.splitlines()],
                             ["backendError"] + ["ok"] * 4)
            self.assertIn('{"backendError":1}', partial.stderr)
            self.assertFalse(failed.exists())
            self.assertEqual(PACK.read_bytes(), original)

    def test_bench_measures_success_and_fallback_without_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / "pack.json"
            pack.write_text(json.dumps({"cues": [LINE, CHOICE]}), encoding="utf-8")
            result = cli("bench", pack, *self.args, "--rounds", "2")
            self.assertEqual(result.returncode, 3)
            stats = json.loads(result.stdout)
            self.assertEqual((stats["requests"], stats["successes"]), (4, 2))
            self.assertEqual(stats["fallbacks"], {"invalidOutput": 2})
            self.assertEqual(len(self.server.calls), 5)  # one warm-up
            self.assertNotIn(LINE["input"], result.stdout)
            self.assertNotIn(self.server.reply, result.stdout)
            self.server.reply = "store"
            success = cli("bench", pack, *self.args, "--rounds", "1")
            self.assertEqual(success.returncode, 0)
            data = json.loads(success.stdout)
            self.assertEqual(data["successes"], 2)
            self.assertGreaterEqual(data["p95Ms"], data["p50Ms"])
            self.assertEqual(cli("bench", pack, *self.args, "--rounds", "0").returncode, 2)

    def test_refuse_bad_configuration_and_cloud(self):
        for args in [("--model", "x:cloud"), ("--profile", "invalid"), ("--upstream-port", "8080"),
                     ("--model", "x", "--upstream-port", "-1"), ("--host", "0.0.0.0")]:
            self.assertEqual(cli("play", PACK, *args).returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
