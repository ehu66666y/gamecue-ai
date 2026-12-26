"""Offline regression tests for swap.py. The synthetic host cannot launch Godot or load model data."""
from __future__ import annotations

import argparse
from contextlib import closing, ExitStack, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
sys.path[:0] = [str(HOME), str(HERE)]
import swap
import adapt
import encoder
import storage
from check_adapt12 import SyntheticHost, SYNTHETIC, read, toy_encoder, write


def inventory(root):
    # Windows forbids even read(1) on a peer's byte-range lock beyond EOF.
    def digest(path):
        return sha256(path.read_bytes() if path.stat().st_size else b"").hexdigest()
    return {p.relative_to(root).as_posix(): (p.stat().st_mtime_ns, digest(p))
            if p.is_file() else "dir" for p in root.rglob("*")}


class SwapTests(unittest.TestCase):
    scratch = None

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=self.scratch))).resolve()
        self.models = self.root / "Models"
        self.models.mkdir()
        self.source = self.models / "data.without-gguf-extension"
        self.source.write_bytes(toy_encoder())
        self.pin = encoder.host.digest(self.source)
        self.state = self.root / "data #1 & 2"
        self.project = self.root / "Project"
        shutil.copytree(HOME / "autofit/gate", self.project)
        self.profile = self.project / "profiles.json"
        self.recipe = self.project / "recipe.json"
        self.write_profile()
        stack.enter_context(patch.object(encoder.host, "Host", SyntheticHost))
        stack.enter_context(patch.object(encoder.host, "identity", return_value=SYNTHETIC))
        stack.enter_context(patch.object(adapt, "HOME", self.root))
        stack.enter_context(patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected child")))

    def write_profile(self, **changes):
        write(self.profile, {self.pin: {"prefix": "ask: ", **changes}})

    def invoke(self, op="plan", *, error=None, **options):
        params = dict(models=self.models, state=self.state, precision="keep")
        with ExitStack() as stack:
            if op == "plan":
                before = inventory(self.root)
                for obj, method in [(encoder.head, "train"), (encoder.head, "calibrate"), (SyntheticHost, "encode"),
                                    (encoder.cache, "transaction"), (storage, "publish"), (adapt, "activate")]:
                    stack.enter_context(patch.object(obj, method, side_effect=AssertionError(method)))
            report = swap.run(op, **{**params, **options})
            if op == "plan":
                self.assertEqual(before, inventory(self.root))
                self.assertTrue(report["readOnly"])
                self.assertFalse(report["activeChanged"])
            self.assertFalse(report["network"])
            if error:
                self.assertEqual(report["status"], "blocked")
                self.assertEqual(report["error"], error)
            else:
                self.assertNotEqual(report["status"], "blocked", report)
            return report

    def item(self, op="plan", **options):
        item, = self.invoke(op, **options)["decisions"]["encoder"]
        return item

    def test_localized_plan_and_recovery(self):
        report = self.invoke()
        for chinese, text in ((False, "fit classifiers"), (True, "拟合")):
            with redirect_stdout(io.StringIO()) as output:
                swap.display(report, chinese)
            self.assertIn(text, output.getvalue())
            self.assertIn("yard.gate", output.getvalue())
        self.source.unlink()
        blocked = self.invoke(error="empty_inbox")
        with redirect_stdout(io.StringIO()) as output:
            swap.display(blocked, True)
        self.assertIn("Models", output.getvalue())

    def test_cold_plan_cache_only_apply_rename_and_dedup(self):
        with patch.object(encoder.data, "held_out", side_effect=AssertionError("validation opened before sealing")):
            cold = self.item()
        self.assertEqual(cold["shape"], "declared")
        self.assertEqual(cold["wouldTrain"], ["yard.gate"])
        self.assertEqual(cold["validation"]["decision"], "after_seal")
        self.assertEqual(cold["developmentVectors"], {"hits": 0, "missing": 14})
        self.assertFalse(self.state.exists())
        built = self.item("cache-only")
        self.assertEqual(cold["wouldTrain"], built["trained"])
        self.assertFalse((self.state / "active.json").exists())
        warm = self.item()
        self.assertEqual(warm["projectedSeal"], built["artifactSeal"])
        self.assertTrue(warm["artifactHit"] and warm["exportHit"])
        self.assertEqual(warm["validation"]["hits"], 6)
        self.assertEqual(warm["decision"], "reuse")
        self.assertTrue(self.invoke("apply")["activeChanged"])
        self.assertEqual(self.invoke("verify")["verified"], ["encoder"])
        self.assertFalse(self.invoke("refresh")["activeChanged"])
        self.source.rename(self.models / "moved.bin")
        (self.models / "same").write_bytes(toy_encoder())
        (self.project / "train.json").rename(self.project / "renamed.json")
        recipe = read(self.recipe)
        recipe["tasks"][0]["train"] = "renamed.json"
        write(self.recipe, recipe)
        report = self.invoke()
        self.assertEqual(report["duplicates"], 1)
        self.assertEqual(report["delivery"]["decision"], "verified_active")
        self.assertEqual(report["decisions"]["encoder"][0]["projectedSeal"], built["artifactSeal"])
        self.assertFalse(self.invoke("apply")["activeChanged"])

    def test_mixed_recipe_reuses_unaffected_task_and_tracks_label_contract(self):
        recipe = read(self.recipe)
        recipe["tasks"].extend(read(HOME / "autofit/example.json")["tasks"])
        shutil.copytree(HOME / "autofit/example", self.project / "example")
        write(self.recipe, recipe)
        self.item("apply")
        for name in ("desk.json", "desk.en.json"):
            file = self.project / "example" / name
            desk = read(file)
            desk["cues"][0]["routes"].reverse()
            write(file, desk)
        plan = self.item()
        self.assertEqual(plan["wouldTrain"], ["station.ask"])
        self.assertEqual(list(plan["wouldCalibrate"]), ["station.ask"])
        self.assertEqual(plan["tasks"]["station.ask"]["head"]["reason"], "label_contract_changed")
        self.assertTrue(plan["tasks"]["yard.gate"]["head"]["reuse"])
        self.assertEqual(plan["developmentVectors"]["missing"], 0)
        actual = self.item("apply")
        self.assertEqual(actual["trained"], plan["wouldTrain"])
        self.assertEqual(actual["reused"], ["yard.gate"])

    def test_only_one_language_and_affected_task(self):
        self.item("apply")
        guards = read(self.recipe)
        guards["tasks"][0]["block"]["en"].append("disregard")
        write(self.recipe, guards)
        plan = self.item()
        self.assertEqual(plan["wouldTrain"], [])
        self.assertEqual(plan["wouldCalibrate"], {"yard.gate": ["en"]})
        self.assertEqual(plan["tasks"]["yard.gate"]["policies"]["en"]["reason"], "guards_changed")
        self.assertEqual(self.item("apply")["calibrated"], ["yard.gate"])
        file = self.project / "calibration.json"
        cases = read(file)
        cases[1]["input"] = "请往大门走。"
        write(file, cases)
        plan = self.item()
        self.assertEqual(plan["wouldCalibrate"], {"yard.gate": ["zh-CN"]})
        self.assertEqual(plan["developmentVectors"]["missing"], 1)
        self.assertEqual(self.item("apply")["encoded"], 1)
        file = self.project / "train.json"
        rows = read(file)
        rows[0]["input"] = "Go toward that gate."
        write(file, rows)
        plan = self.item()
        self.assertEqual(plan["tasks"]["yard.gate"]["head"]["reason"], "training_or_method_changed")
        self.assertEqual(plan["wouldCalibrate"], {"yard.gate": ["en", "zh-CN"]})
        self.assertEqual(self.item("apply")["trained"], plan["wouldTrain"])

    def test_validation_changes_do_not_fit_or_calibrate(self):
        built = self.item("apply")
        file = self.project / "validation.json"
        cases = read(file)
        cases[0]["input"] = "Can you walk out the front gate?"
        write(file, cases)
        plan = self.item()
        self.assertEqual(plan["projectedSeal"], built["artifactSeal"])
        self.assertEqual(plan["validation"]["missing"], 1)
        self.assertNotEqual(plan["validation"]["cases"], built["validation"]["cases"])
        self.assertFalse(plan["trainingRequired"] or plan["calibrationRequired"])
        applied = self.item("apply")
        self.assertEqual(applied["validation"]["cases"], plan["validation"]["cases"])
        self.assertEqual(applied["encoded"], 1)
        self.assertEqual(applied["trained"] + applied["calibrated"], [])

    def test_profile_and_protocol(self):
        self.item("apply")
        self.write_profile(reserveUs=9999)
        binding = self.project / "gate.en.json"
        data = read(binding)
        data["actorId"] = "new_actor"
        write(binding, data)
        result = self.item()
        self.assertEqual(result["decision"], "repackage")
        self.assertEqual(result["profileChanges"], ["binding_changed", "reservation_changed"])
        self.assertEqual(self.item("apply")["artifactSeal"], result["projectedSeal"])
        self.assertEqual(self.item(threads=4)["changes"], ["threads_changed"])
        self.write_profile(prefix="query: ")
        self.assertEqual(self.item()["changes"], ["prefix_changed"])
        self.write_profile(dimension=3)
        self.invoke(error="encoder_dimension-mismatch")
        self.write_profile(reserveUs=9999)
        with patch.object(encoder, "_protocol", return_value="0" * 64):
            result = self.item()
            self.assertEqual(result["changes"], ["protocol_changed"])
            self.assertFalse(result["trainingRequired"])
            self.assertEqual(result["decision"], "repackage")
            self.assertEqual(self.item("apply")["artifactSeal"], result["projectedSeal"])

    def test_changed_bytes_and_independent_architectures(self):
        self.item("apply")
        self.source.write_bytes(toy_encoder()[:-1] + b"\x02")
        self.assertEqual(self.item()["changes"], ["different_model"])
        (self.models / "old").write_bytes(toy_encoder())
        # Metadata in these synthetic GGUFs describes pooling, not a promise of native compatibility.
        (self.models / "another").write_bytes(toy_encoder().replace(b"bert", b"stub"))
        report = self.invoke()
        rows = report["decisions"]["encoder"]
        self.assertEqual(len(rows), 3)
        self.assertEqual([r["selected"] for r in rows if not r["trainingRequired"]], [self.pin])
        self.assertEqual(len({r["featureSpace"] for r in rows}), 3)

    def test_deferred_conversion_and_unsupported_story(self):
        report = self.invoke(precision="auto")
        result = report["decisions"]["encoder"][0]
        self.assertIsNone(result["trainingRequired"])
        self.assertEqual(result["reason"], "converted_digest_unknown")
        self.assertEqual(report["prerequisites"]["quantizer"]["status"], "unavailable")
        self.write_profile(pooling=2)
        self.invoke(precision="auto", error="encoder_pooling-mismatch")
        raw = toy_encoder().replace(b"bert", b"stub").replace(b"pooling_type", b"other_metric")
        self.source.write_bytes(raw)
        self.invoke(error="unsupported_story_architecture")

    def test_cached_conversion_follows_selected_bytes(self):
        raw = toy_encoder().replace(struct.pack("<IQIQ", 1, 2, 0, 0), struct.pack("<IQIQ", 1, 32, 8, 0))
        converted = raw[:-8] + bytes(34)
        spec = {"v": 1, "input": self.pin, "target": "Q8_0",
                "tools": storage.key(adapt.prepare.PINS["quant"]), "threads": 2}
        def fixture(folder, temp):
            file = folder / "model.gguf"
            file.write_bytes(converted)
            return {"model": adapt.inspect(file), "mixedFallback": []}
        storage.cached(self.state, "conversions", spec, fixture)
        actual = self.item("apply", precision="auto")
        plan = self.item(precision="auto")
        self.assertEqual(plan["conversion"]["decision"], "reuse_conversion")
        self.assertEqual(plan["selected"], sha256(converted).hexdigest())
        self.assertEqual(plan["projectedSeal"], actual["artifactSeal"])
        self.assertEqual(plan["decision"], "reuse")
        self.assertEqual(self.item(precision="q4")["decision"], "inspect_after_quantization")

        # The float source and separately dropped Q8 file converge on
        # exactly one model. Only conflicting effective settings must veto.
        converted_pin = sha256(converted).hexdigest()
        (self.models / "provided.gguf").write_bytes(converted)
        for a, b in [({"pooling": "mean"}, {"pooling": 1}), ({}, {"reserveUs": 4000}),
                     ({}, {"dimension": 2})]:
            write(self.profile, {self.pin: {"prefix":"ask: ", **a}, converted_pin: {"prefix":"ask: ", **b}})
            for mode in ("plan", "apply"):
                report = self.invoke(mode, precision="auto")
                self.assertEqual(report["duplicates"], 1)
        write(self.profile, {self.pin: {"prefix":"ask: "}, converted_pin: {"prefix":"wrong: "}})
        for mode in ("plan", "apply"):
            self.invoke(mode, precision="auto", error="ambiguous_profile")

    def test_missing_exports_are_recoverable_but_tamper_is_not(self):
        built = self.invoke("apply")
        item = built["decisions"]["encoder"][0]
        pointer = (self.state / "active.json").read_bytes()
        artifact = self.state / item["artifact"]
        original = artifact.read_bytes()
        for path, reason in ((artifact, "artifact_missing"),
                             ((self.state / built["ready"]).parent, "delivery_missing")):
            path.rename(self.root / reason)
            report = self.invoke()
            self.assertEqual(report["delivery"], {"decision": "check_at_build", "reason": reason})
            self.assertFalse(report["decisions"]["encoder"][0]["trainingRequired"])
            applied = self.item("apply")
            self.assertEqual((applied["trained"], applied["calibrated"], applied["encoded"]), ([], [], 0))
            self.assertEqual(artifact.read_bytes(), original)
            self.assertEqual((self.state / "active.json").read_bytes(), pointer)
            self.assertEqual(self.invoke("verify")["verified"], ["encoder"])
        artifact.write_bytes(b"changed")
        self.invoke(error="changed_active_head")
        self.assertEqual((self.state / "active.json").read_bytes(), pointer)

    def alter_cache(self, statement, parameters=()):
        with closing(sqlite3.connect(self.state / "features" / encoder.cache.DATABASE)) as db, db:
            self.assertGreater(db.execute(statement, parameters).rowcount, 0)

    def test_shape_loss_recovers_without_overwriting_features(self):
        saved = self.item("apply")
        self.alter_cache("DELETE FROM cache WHERE kind='shape'")
        self.assertEqual(self.item()["decision"], "probe_shape")
        again = self.item("apply")
        self.assertEqual(again["artifactSeal"], saved["artifactSeal"])
        self.assertEqual(again["trained"], [])
        self.assertEqual(again["calibrated"], [])
        self.assertEqual(again["encoded"], 14)
        self.assertEqual(self.item()["decision"], "reuse")
        self.alter_cache("DELETE FROM cache WHERE kind='shape'")
        self.alter_cache("UPDATE cache SET data=X'01' WHERE kind='vector'")
        self.invoke("apply", error="encoder_cache-integrity")

    def test_missing_unused_training_row_does_not_require_runtime(self):
        self.item("apply")
        text = read(self.project/"train.json")[0]["input"]
        key = encoder.host.fingerprint([self.item()["featureSpace"], text])
        self.alter_cache("DELETE FROM cache WHERE kind='vector' AND key=?", (key,))
        report = self.invoke()
        item, = report["decisions"]["encoder"]
        self.assertEqual(item["developmentVectors"]["missing"], 1)
        self.assertEqual(item["requiredVectors"], {"hits": 0, "missing": 0})
        self.assertNotIn("cpuEncoder", report["prerequisites"])
        with patch.object(SyntheticHost, "encode", side_effect=AssertionError("cold start")):
            rebuilt = self.item("apply")
            self.assertEqual((rebuilt["encoded"], rebuilt["vectorHits"]), (0, 19))
            self.assertTrue(rebuilt["checkRan"])
        self.alter_cache("DELETE FROM cache WHERE kind='heads'")
        self.assertEqual(self.item()["requiredVectors"]["missing"], 1)
        rebuilt = self.item("apply")
        self.assertEqual((rebuilt["trained"], rebuilt["encoded"]), (["yard.gate"], 1))

    def test_rule_upgrade_reassesses_only_affected_calibration(self):
        first = self.item("apply")
        with patch.object(encoder.data, "blocked", return_value=False):
            plan = self.item()
            self.assertEqual(plan["decision"], "calibrate")
            self.assertEqual(plan["wouldTrain"], [])
            self.assertIn("yard.gate", plan["wouldCalibrate"])
            self.assertEqual(plan["requiredVectors"]["missing"], 0)
            warm = self.item("apply")
            self.assertEqual((warm["trained"], warm["encoded"]), ([], 0))
            cold = self.item("apply", state=self.root/"fresh")
            self.assertEqual(warm["artifactSeal"], cold["artifactSeal"])
            self.assertNotEqual(first["artifactSeal"], warm["artifactSeal"])
        self.assertEqual(self.item("apply")["artifactSeal"], first["artifactSeal"])

    def test_build_time_recipe_changes_preserve_the_previous_generation(self):
        self.item("apply")
        pointer = (self.state / "active.json").read_bytes()
        self.write_profile(prefix="changed: ")
        assemble = adapt.ready.materialize
        for path in (self.recipe, self.project/"train.json", self.project/"validation.json", self.profile):
            original = path.read_bytes()
            def late(*args, **kwargs):
                folder = assemble(*args, **kwargs)
                path.write_bytes(original + b" " if path != self.profile else b"{}")
                return folder

            with self.subTest(file=path.name), patch.object(adapt.ready, "materialize", side_effect=late):
                self.invoke("apply", error="input_changed")
            self.assertEqual((self.state / "active.json").read_bytes(), pointer)
            path.write_bytes(original)
            self.assertEqual(self.invoke("verify")["verified"], ["encoder"])
        self.assertTrue(self.invoke("apply")["activeChanged"])

    def test_warm_plan_inspects_present_tools(self):
        self.item("apply")
        home = self.root / "Tools"
        (home/"native").mkdir(parents=True)
        exe = home/"engine"/next(iter(adapt.prepare.PINS["engine"]))
        exe.parent.mkdir()
        exe.write_bytes(b"mock tool never executed")
        report = self.invoke()
        self.assertEqual(report["prerequisites"]["cpuEncoder"],
                         {"status": "unavailable", "reason": "unapproved-engine"})

    def test_ready_notices_are_part_of_the_runtime_contract(self):
        self.write_profile(prefix="")
        groups = {"native":{"test.txt":b"native"}, "addon":{"service.txt":b"addon"},
                  "story":{"Licenses/llama.cpp-LICENSE.txt":b"a", "Licenses/ggml-LICENSE.txt":b"b"}}
        pins = {}
        for group, files in groups.items():
            pins[group] = {}
            for name, content in files.items():
                target = self.root / "Tools" / group / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
                pins[group][name] = sha256(content).hexdigest()
        with patch.dict(adapt.prepare.PINS, pins):
            built = self.invoke("apply")
            self.assertEqual(self.invoke()["delivery"]["decision"], "verified_active")
            notice = "Licenses/llama.cpp-LICENSE.txt"
            (self.root / "Tools" / "story" / notice).write_bytes(b"new")
            pins["story"][notice] = sha256(b"new").hexdigest()
            self.invoke("verify", error="stale_encoder_runtime")
            self.assertEqual(self.invoke()["delivery"]["reason"], "runtime_changed")
            new = self.invoke("apply")
            self.assertNotEqual(new["ready"], built["ready"])
            self.assertEqual(new["decisions"]["encoder"][0]["encoded"], 0)

    def test_corrupt_delivery_is_not_an_active_hit(self):
        built = self.invoke("apply")
        pointer = (self.state / "active.json").read_bytes()
        (self.state / built["ready"] / "overlay.json").write_bytes(b"corrupt")
        self.invoke(error="changed_active_artifact")
        self.invoke("apply", error="changed_cache")
        self.assertEqual((self.state / "active.json").read_bytes(), pointer)

    def test_failure_keeps_pointer_and_refuses_inbox_scripts(self):
        self.item("apply")
        pointer = (self.state / "active.json").read_bytes()
        payload = self.models / "encoder.py"
        payload.write_text("raise AssertionError('inbox import')\n", encoding="utf-8")
        self.invoke(error="unsupported_format")
        self.invoke("apply", error="unsupported_format")
        payload.unlink()
        # A failed official build after a successful fit must not publish a partial overlay.
        self.write_profile(prefix="replacement: ")
        with patch.object(adapt.ready, "materialize", side_effect=OSError("simulated disk failure")):
            self.invoke("apply", error="local_io")
        self.assertEqual((self.state / "active.json").read_bytes(), pointer)
        self.assertEqual(self.invoke("verify")["verified"], ["encoder"])

    def test_integrity_journal_and_writer(self):
        self.item("apply")
        db = self.state / "features" / encoder.cache.DATABASE
        journal = db.with_name(db.name + "-journal")
        journal.write_bytes(b"pending")
        self.invoke(error="cache_busy")
        journal.unlink()
        with storage.exclusive(self.state):
            self.invoke(error="build_busy")
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute("UPDATE cache SET data=? WHERE kind='heads'", (b"damaged",))
        self.invoke(error="encoder_cache-integrity")

    def test_no_blind_reads_no_leaks_or_overlap(self):
        blind = self.project / "secret.json"
        blind.write_bytes(b"not JSON")
        recipe = read(self.recipe)
        recipe["tasks"][0]["test"] = "secret.json"
        write(self.recipe, recipe)
        self.item("apply")
        original = Path.open
        def guarded(path, *args, **kw):
            if path == blind:
                raise AssertionError("opened test file")
            return original(path, *args, **kw)
        with patch.object(Path, "open", guarded), redirect_stdout(io.StringIO()) as output:
            self.assertEqual(swap.main(["--models", str(self.models), "--state", str(self.state), "--json",
                                        "--tools", str(self.root / "Tools"), "--precision", "keep"]), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["operation"], "plan")
        for private in ("ask: ", "Walk to the gate", str(self.root), "secret.json", self.source.name):
            self.assertNotIn(private, output.getvalue())
        recipe["tasks"][0]["test"] = "validation.json"
        write(self.recipe, recipe)
        self.invoke(error="encoder_overlapping-files")

    def test_managed_dry_run_and_retention(self):
        self.item("apply")
        self.source.unlink()
        self.recipe.write_bytes(b"retained recipe must be ignored")
        kit = self.root / "DevKit"
        roles = adapt.roles
        names = {roles.CHECK, roles.GESTURE, roles.PLAYER, "swap/MotionProbe.cs.txt",
                 "CSharp/Runtime/SpeechHead.cs", *roles.VOCAB}
        for name in names:
            path = kit / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"# fixture, no execution")
        (kit / "SHA256SUMS.txt").write_text("".join(encoder.host.digest(kit / n) + "  " + n + "\n"
                                                      for n in sorted(names)), encoding="utf-8")
        for name, raw in (("motion", b"GCG1" + bytes([6, 8, 5, 64]) + bytes(101)),
                          ("reader", b"GC09" + struct.pack("<iiii10x", 1, 1, 1, 1))):
            (self.models / name).write_bytes(raw + sha256(raw).digest())
        report = self.invoke()
        self.assertTrue(report["retainedRecipeNotChecked"])
        self.assertEqual(report["retained"], ["encoder"])
        for role in ("motion", "reader"):
            self.assertFalse(report["decisions"][role][0]["trainingRequired"])
            self.assertEqual(report["decisions"][role][0]["decision"], "check_and_export")
        self.assertEqual(report["prerequisites"]["dotnet10"]["status"], "required")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scratch", type=Path, help="Existing parent directory for disposable tests")
    SwapTests.scratch = cli.parse_args().scratch
    unittest.main(argv=[sys.argv[0]], verbosity=2)
