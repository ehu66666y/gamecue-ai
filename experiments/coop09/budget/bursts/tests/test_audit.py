"""Offline, in-memory negative checks for both observation captures."""
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run as bursts
import wire


def capture(directory):
    return {name: (directory / name).read_bytes() for name in ("metadata.json", "dotnet.tsv", "godot.tsv")}


class Audit(unittest.TestCase):
    def test_shared_sensor(self):
        for generated, name, start, stop in [
                (wire.csharp(), "Probe.cs", "private void Observe", "private void Run"),
                (wire.gdscript(), "probe.gd", "func _observe", "func _run")]:
            original = (wire.SCENE / name).read_text(encoding="utf-8")
            self.assertEqual(generated[generated.index(start):generated.index(stop)],
                             original[original.index(start):original.index(stop)])

    def test_schedules_and_controls(self):
        first = bursts.study.assess(capture(bursts.study.CAPTURE))
        second = bursts.assess(capture(bursts.RESULT))
        self.assertEqual(first["ticks_per_arm"], second["ticks_per_arm"])
        for n in bursts.study.SIZES:
            old = {c["arm"]: c for c in first["cases"] if c["actors"] == n}
            new = {c["arm"]: c for c in second["cases"] if c["actors"] == n}
            self.assertEqual(old["dirty"]["checksums"], new["dirty"]["checksums"])
            self.assertEqual(old["dirty"]["logical"], new["dirty"]["logical"])
            self.assertEqual(old["bounded"]["checksums"]["events"], new["adaptive"]["checksums"]["events"])
            for policy in ("cap8", "adaptive"):
                case = new[policy]
                q = case["logical"]
                self.assertEqual(q["requests"], q["on_time"] + q["missed"] + q["cancelled"] + q["pending"])
                self.assertLessEqual(case["looks_per_tick"]["max"], case["ceiling"])
                self.assertLess(q["delay_ticks_served"]["max"], second["deadline_ticks"])
            self.assertEqual(new["adaptive"]["logical"]["missed"], 0)
            if n > 8:
                self.assertGreater(new["cap8"]["logical"]["expired"], 0)

    def test_replay_detects_changed_rows_even_with_new_hash(self):
        # Re-hash each mutated in-memory copy. Never write to the original capture.
        for module, directory in [(bursts.study, bursts.study.CAPTURE), (bursts, bursts.RESULT)]:
            for key in ["served", "bad", "views", "state", "events", "tick_time"]:
                with self.subTest(capture=directory.name, key=key):
                    data = capture(directory)
                    lines = data["godot.tsv"].decode().splitlines()
                    index = lines[0].split("\t").index(key)
                    values = lines[1].split("\t")
                    values[index] = "-" if key == "served" else "-1"
                    lines[1] = "\t".join(values)
                    raw = ("\n".join(lines) + "\n").encode()
                    meta = json.loads(data["metadata.json"])
                    meta["sha256"]["godot.tsv"] = bursts.sha(raw)
                    data.update({"godot.tsv": raw, "metadata.json": bursts.encode(meta)})
                    with self.assertRaisesRegex(ValueError, "godot/8/"):
                        module.assess(data)


if __name__ == "__main__":
    unittest.main()
