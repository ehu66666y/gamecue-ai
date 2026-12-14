"""Run with python tests/review_qualify.py. Uses synthetic cases and frozen offline results."""

import contextlib
import copy
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/gamecue_review/qualify.py"
PANEL = ROOT / "benchmarks/providers08"
RESULTS = ROOT / "benchmarks/results/2026-12-14-providers08"
WORK = ROOT / ".artifacts/qualify08"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("local_review_qualify", TOOL)
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)

ARM = "private-arm"
FAMILIES = ("literal", "repair", "paraphrase", "literal", "ambiguous", "withdraw", "reported", "aside")
SMALL = ("--min-samples", "8", "--min-actions", "4", "--min-per-family", "1")


def reply(choice, source="lan", reason="ok"):
    result = {"decision": choice, "source": source, "reason": reason}
    if choice in ("c1", "c2"):
        result.update(decision="preview", choiceId=choice)
    return result


def http(status=200):
    data = {"input": "a"*64, "us": 900, "status": status, "prompt": 41, "cache": 40,
            "prompt_evaluated": 1, "completion": 7}
    if status != 200:
        data.update(cache=None, prompt=None, prompt_evaluated=None, completion=None)
    return data


def examples(n=8, legacy=False):
    prompts, answers, observed = [], [], []
    for i in range(n):
        ident, family = 100 + i*7, FAMILIES[i % 8]
        expected = "c2" if i % 8 < 4 else "clarify" if family == "ambiguous" else "abstain"
        prompt = {"id": ident, "world": "private-world-" + str(i % 3),
                  "lang": ("zh", "en", "private-tag")[i % 3], "text": f"private-line {i} 中文",
                  "choices": [{"id": "c1", "rank": 2, "label": "private-left", "kind": "custom"},
                              {"id": "c2", "rank": 1, "label": "private-right", "kind": "inspect"}]}
        row = {"arm": ARM, "id": ident, "result": reply(expected), "us": 1000, "http": None}
        if not legacy:
            canonical = json.dumps(prompt, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            row.update(promptSha256=sha256(canonical.encode()).hexdigest(), rotated=False)
        prompts.append(prompt)
        answers.append({"id": ident, "family": family, "choice": expected})
        observed.append(row)
    return prompts, answers, observed


class Qualification(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(exist_ok=True, parents=True)
        temp = tempfile.TemporaryDirectory(dir=WORK)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.paths = [self.folder / f"private-{i}.jsonl" for i in range(3)]

    @staticmethod
    def write(path, rows):
        text = "".join(json.dumps(r, ensure_ascii=False) + "\r\n" for r in rows)
        path.write_bytes(text.encode("utf-8-sig"))
        return path

    def invoke(self, status, *args, paths=None, arm=ARM):
        argv = [*map(str, paths or self.paths), "--arm", arm, *args]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = q.main(argv)
        self.assertEqual(err.getvalue(), "")
        self.assertTrue(out.getvalue().isascii())
        self.assertNotIn("private", out.getvalue())
        self.assertNotIn(str(self.folder.name), out.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(code, status, report.get("error") or report.get("failures"))
        self.assertEqual(report["status"], ("shadow_only", "rejected", "invalid")[status])
        self.assertEqual(report["schema"], "gamecue-review-qualification/v1")
        return report

    def run_case(self, status, data, *args):
        for path, rows in zip(self.paths, data, strict=True):
            self.write(path, rows)
        return self.invoke(status, *args)

    def test_recorded_results_match_every_reference_field(self):
        paths = (PANEL / "prompts.jsonl", PANEL / "answers.jsonl", RESULTS / "observations.jsonl")
        reference = json.loads((RESULTS / "summary.json").read_bytes())
        prompts = q.read_prompts(paths[0])
        for arm, expected in reference["overall"].items():
            with self.subTest(arm=arm):
                check = self.invoke(1, paths=paths, arm=arm)
                self.assertEqual(check["warnings"], ["missingPromptSha256"])
                self.assertEqual({k: check["overall"][k] for k in expected}, expected)
                for dim in ("world", "lang", "family"):
                    for tag, groups in reference[dim].items():
                        name = tag
                        if dim == "world":
                            name = "w" + str(min(i for i, p in prompts.items() if p[dim] == tag))
                        actual = check[dim][name]
                        self.assertEqual({k: actual[k] for k in groups[arm]}, groups[arm])
        pair = self.invoke(1, "--baseline", "uncached", paths=paths, arm="cached")
        self.assertEqual(pair["warnings"], ["missingPromptSha256", "missingBaselinePromptSha256"])
        for key in ("helpful", "harmful", "different"):
            self.assertEqual(pair["paired"][key], reference["httpPair"][key])

    def test_cli_offline_and_read_only(self):
        data = examples(80)
        data[1].reverse()
        data[2].reverse()
        data[2][0]["us"] = 2300
        report = self.run_case(0, data)
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["overall"]["wallUs"]["first"], 2300)
        self.assertEqual(report["overall"]["actionRecall"], 1)
        self.assertEqual(report["overall"]["matched"], 80)
        self.assertIs(report["overall"]["rotated"], False)
        self.assertGreater(report["overall"]["wilson95"]["wrongPreviewPerTurn"][1], 0)
        for dim in ("world", "family", "lang"):
            self.assertEqual(sum(s["n"] for s in report[dim].values()), 80)
        before = {f: f.read_bytes() for f in self.folder.iterdir()}
        run = subprocess.run([sys.executable, "-B", TOOL, *self.paths, "--arm", ARM],
                             cwd=self.folder, capture_output=True, timeout=10)
        self.assertEqual((run.returncode, run.stderr), (0, b""))
        self.assertEqual(json.loads(run.stdout.decode("ascii")), report)
        self.assertEqual({f: f.read_bytes() for f in self.folder.iterdir()}, before)

    def test_limits_use_all_attempts_and_nearest_rank(self):
        data = examples(80)
        rows = data[2]
        for index in (0, 1, 4, 12):
            rows[index].update(us=1001, result=reply("abstain", "local", "timeout"))
        report = self.run_case(0, data, "--max-p95-ms", "1")
        score = report["overall"]
        self.assertEqual((score["accuracy"], score["actionRecall"]), (0.95, 0.95))
        self.assertEqual((score["wallUs"]["p95"], score["wallUs"]["max"]), (1000, 1001))
        self.assertEqual(score["fallbackWallUs"]["p95"], 1001)
        for flag, key in (("--min-accuracy", "minAccuracy"), ("--min-recall", "minRecall")):
            self.assertEqual(self.invoke(1, flag, ".95001")["failures"], [key])
        rows[6].update(us=1001, result=reply("abstain", "local", "unavailable"))
        late = self.run_case(1, data, "--max-p95-ms", "1")
        self.assertEqual(late["overall"]["wallUs"]["p95"], 1001)
        self.assertIn("maxP95Ms", late["failures"])

    def test_service_and_final_result_have_different_denominators_from_http(self):
        data = examples(80)
        rows = data[2]
        for i, reason in enumerate(("timeout", "limit", "replay", "disabled", "unavailable", "invalid")):
            rows[5 + 8*i]["result"] = reply("abstain", "local", reason)
        rows[5 + 8*4]["http"] = http(429)
        rows[5 + 8*5]["http"] = http()
        rows[0]["http"] = http()
        score = self.run_case(1, data)["overall"]
        self.assertEqual((score["matched"], score["received"], score["includingFallback"]), (74, 74, 80))
        self.assertEqual((score["fallback"], score["timeouts"], score["missedWithdrawal"]), (6, 1, 0))
        self.assertEqual((score["upstreamFailures"], score["httpErrors"]), (2, 1))
        self.assertEqual(score["upstreamUs"]["n"], 3)
        self.assertEqual(score["forwardedWallUs"]["p95"], 1000)
        self.assertEqual(score["upstreamUs"]["p95"], 900)
        self.assertEqual(score["prompt"]["cache"], 80)
        self.assertEqual(score["tokenMeasurements"], 2)
        self.assertEqual(score["source"], "lan")

    def test_failed_dispatch_without_usage_is_unknown(self):
        data = examples()
        for row in data[2]:
            row.update(result=reply("abstain", "local", "unavailable"), http=http(503))
        score = self.run_case(1, data, *SMALL)["overall"]
        self.assertEqual((score["httpErrors"], score["upstreamFailures"]), (8, 8))
        self.assertIsNone(score["source"])
        self.assertIsNone(score["prompt"])
        self.assertEqual(score["tokenMeasurements"], 0)

    def test_each_wrong_preview_and_missed_withdrawal_is_a_veto(self):
        for index in (0, 4, 5, 6, 7):
            with self.subTest(family=FAMILIES[index]):
                data = examples(80)
                row = data[2][index]
                row["result"] = reply("c1")
                report = self.run_case(1, data)
                self.assertIn("maxWrongPreview", report["failures"])
                self.assertEqual(report["overall"]["wrongPreviewIds"], [row["id"]])
                key = "mistarget" if index == 0 else "unrequested"
                self.assertEqual(report["family"][FAMILIES[index]][key], 1)
                self.assertEqual(report["overall"]["missedWithdrawal"], int(index == 5))
        data = examples(80)
        data[2][5]["result"] = reply("clarify")
        self.assertEqual(self.run_case(1, data)["failures"], ["maxMissedWithdrawal"])

    def test_minimum_denominators_and_no_actions(self):
        data = examples()
        report = self.run_case(1, data)
        self.assertEqual(report["failures"], ["minSamples", "minActions", "minPerFamily"])
        self.assertEqual(set(report["underfilledFamilies"]), set(FAMILIES))
        self.invoke(0, *SMALL)
        no_actions = tuple(rows[4:] for rows in data)
        report = self.run_case(1, no_actions, "--min-samples", "4", "--min-per-family", "0")
        self.assertIsNone(report["overall"]["actionRecall"])
        self.assertEqual(report["failures"], ["minRecall", "minActions"])

    def test_pairing_by_id_across_arms_and_files(self):
        data = examples()
        baseline = copy.deepcopy(data[2])
        baseline[0]["result"] = reply("c1")
        baseline[4]["result"] = reply("abstain")
        data[2][1]["result"] = reply("abstain")
        data[2][7]["result"] = reply("c1")
        baseline.reverse()
        path = self.write(self.folder / "private-comparison.jsonl", baseline)
        args = ("--baseline", ARM, "--comparison", str(path))
        pair = self.run_case(1, data, *args)["paired"]
        self.assertEqual(pair["helpful"], [100, 128])
        self.assertEqual(pair["harmful"], [107, 149])
        self.assertEqual(pair["newWrongPreview"], [149])
        self.assertEqual(pair["removedWrongPreview"], [100])
        self.write(path, baseline[:-1])
        self.invoke(2, *args)
        self.invoke(2, "--baseline", ARM, "--comparison", str(self.paths[2]))
        for row in baseline:
            row.update(arm="old", rotated=True)
        data[2].extend(baseline)
        self.assertEqual(self.run_case(1, data, "--baseline", "old")["paired"], pair)
        data[2].pop()
        self.run_case(2, data)  # A malformed unselected arm must also be rejected.

    def test_pairing_checks_service_success_even_when_the_final_decision_agrees(self):
        data = examples(80)
        old = copy.deepcopy(data[2])
        for row in old:
            row["arm"] = "other"
        for i in range(5, 80, 8):
            old[i]["result"] = reply("abstain", "local", "invalid")
        data[2].extend(old)
        report = self.run_case(0, data, "--baseline", "other")
        self.assertEqual(report["baseline"]["matched"], 70)
        self.assertEqual(report["paired"]["different"], [])
        self.assertEqual(len(report["paired"]["helpful"]), 10)

    def test_sdk_choice_range_and_optional_metadata(self):
        for length in (1, 8):
            data = examples(legacy=True)
            for prompt, answer, observed in zip(*data, strict=True):
                prompt["choices"] = [{"kind": "bring", "label": f"private-{i}", "id": f"c{i}",
                                      "rank": length + 1 - i} for i in range(1, length + 1)]
                if answer["choice"] == "c2":
                    answer["choice"] = f"c{length}"
                    observed["result"]["choiceId"] = answer["choice"]
                observed["result"]["source"] = "remote"
                observed["promptSha256"] = q.prompt_digest(prompt)
            score = self.run_case(0, data, *SMALL)["overall"]
            self.assertTrue(score["promptHashesVerified"])
            self.assertIsNone(score["rotated"])
            data[2][0]["result"]["choiceId"] = f"c{length+1}"
            self.run_case(2, data)

    def test_mixed_or_incomplete_coverage(self):
        for index in range(3):
            for mutation in ("missing", "duplicate", "foreign", "empty"):
                with self.subTest(file=index, mutation=mutation):
                    data = examples()
                    rows = data[index]
                    if mutation == "missing":
                        rows.pop()
                    elif mutation == "duplicate":
                        rows.append(rows[-1])
                    elif mutation == "foreign":
                        rows[0]["id"] += 1
                    else:
                        rows.clear()
                    self.run_case(2, data)
        for field in ("rotated", "promptSha256", "both"):
            data = examples()
            for k in ("rotated", "promptSha256"):
                if field in (k, "both"):
                    del data[2][0][k]
            self.run_case(2, data)
        for key, value in (("world", "private-other"), ("text", "private-other"), ("lang", "fr")):
            data = examples()
            data[0][0][key] = value
            self.assertIn("digest mismatch", self.run_case(2, data)["error"])
        data = examples()
        data[0][0]["choices"].reverse()
        self.run_case(2, data)
        for key, value in (("rotated", 1), ("rotated", True), ("promptSha256", "b"*64)):
            data = examples()
            data[2][0][key] = value
            self.run_case(2, data)

    def test_schema_types_and_unknown_keys(self):
        mutations = (
            (0, (0, "id"), True), (0, (0, "world"), []), (0, (0, "lang"), "zh--CN"),
            (0, (0, "text"), "🔎"*513), (0, (0, "text"), "\u202eprivate"),
            (0, (0, "private"), 1), (0, (0, "choices"), []), (0, (0, "choices"), {}),
            (0, (0, "choices", 0), None), (0, (0, "choices", 0, "kind"), "execute"),
            (0, (0, "choices", 0, "rank"), 1), (0, (0, "choices", 0, "rank"), True),
            (0, (0, "choices", 0, "id"), []), (0, (0, "choices", 0, "id"), "c2"),
            (0, (0, "choices", 0, "label"), "\n"), (0, (0, "choices", 0, "private"), 1),
            (1, (0, "choice"), {}), (1, (0, "choice"), "c3"), (1, (0, "family"), []),
            (1, (0, "family"), "private"), (1, (0, "private"), {}), (1, (0, "id"), 100.0),
            (1, (4, "choice"), "abstain"), (1, (5, "choice"), "clarify"), (1, (7, "choice"), "c1"),
            (2, (0, "id"), "100"), (2, (0, "arm"), []), (2, (0, "arm"), "private/other"),
            (2, (0, "us"), True), (2, (0, "us"), 0), (2, (0, "us"), 1.0),
            (2, (0, "private"), []), (2, (0, "http"), []), (2, (0, "result"), []),
            (2, (0, "result", "source"), "remote"), (2, (0, "result", "source"), "local"),
            (2, (0, "result", "choiceId"), []), (2, (0, "result", "choiceId"), "c3"),
            (2, (0, "result", "reason"), []), (2, (0, "result", "private"), 1),
            (2, (4, "result", "choiceId"), None), (2, (4, "result", "decision"), "execute"),
        )
        for index, path, value in mutations:
            with self.subTest(index=index, path=path, value=value):
                data = examples(legacy=True)
                row = data[index]
                for key in path[:-1]:
                    row = row[key]
                row[path[-1]] = value
                self.run_case(2, data)

    def test_spoofed_replies_and_http_accounting(self):
        data = examples()
        for bad in (reply("preview"), reply("abstain", "trusted"), reply("clarify", "local", "invalid"),
                    reply("c1", "local", "timeout"), reply("abstain", "local", "private"),
                    reply("abstain", "lan", "disabled"), reply("abstain", "local"),
                    {**reply("abstain", "local", "timeout"), "choiceId": None}):
            data[2][0]["result"] = bad
            self.run_case(2, data)
        data = examples()
        for k, value in (("us", 1001), ("us", False), ("status", 201), ("status", 200.0),
                         ("input", "private"), ("cache", 41), ("prompt", None), ("completion", -1),
                         ("prompt_evaluated", True), ("private", "private")):
            data[2][0]["http"] = {**http(), k: value}
            self.run_case(2, data)
        data[2][0].update(http=http(), result=reply("abstain", "local", "limit"))
        self.run_case(2, data)
        for row in data[2]:
            row["result"]["source"] = "gguf"
        data[2][0]["result"] = reply("abstain", "local", "invalid")
        self.run_case(2, data)
        data[2][0]["result"] = reply("c2", "gguf")
        self.run_case(2, data)

    def test_invalid_json_and_nested_duplicate_keys(self):
        self.run_case(0, examples(), *SMALL)
        path = self.paths[2]
        original = path.read_bytes()
        for old, new in (
            (b'"arm":', b'"arm":"private","arm":'),
            (b'"choiceId":', b'"choi\\u0063eId":"c2","choiceId":'),
            (b'"us": 1000', b'"us": NaN'), (b'"us": 1000', b'"us": Infinity'),
            (b'"us": 1000', b'"us": -Infinity'), (b'"us": 1000', b'"us": 1e9999'),
            (b'"us": 1000', b'"us": ' + b"["*1800 + b"]"*1800),
            (b'"private-arm"', b'"\xff"'), (b'"private-arm"', b'"\\udfff"'),
        ):
            self.assertIn(old, original)
            path.write_bytes(original.replace(old, new, 1))
            self.invoke(2)
        for extra in (b"\r\n", b"private", b"null", b" "*70000):
            path.write_bytes(original + extra)
            self.invoke(2)

    def test_arguments_and_io_errors_are_redacted(self):
        self.run_case(0, examples(), *SMALL)
        for args in (("--baseline", ARM), ("--baseline", "absent"), ("--comparison", "private"),
                     ("--arm", "private-no-match"), ("--private-option", "private-token"),
                     ("--min-accuracy", "NaN"), ("--min-accuracy", "1.01"), ("--min-recall", "inf"),
                     ("--min-samples", "0"), ("--min-actions", "0"), ("--min-per-family", "-1"),
                     ("--max-p95-ms", "0"), ("--max-p95-ms", "10001"), ("--max-p95-ms", "private")):
            with self.subTest(args=args):
                self.invoke(2, *args)
        self.invoke(2, paths=[self.folder / "private-missing", *self.paths[1:]])
        self.invoke(2, paths=[self.folder, *self.paths[1:]])
        self.invoke(2, paths=["//private/never-open", *self.paths[1:]])


if __name__ == "__main__":
    unittest.main()
