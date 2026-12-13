"""Offline Windows smoke tests for isolated CPU quotas. No engine or models."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks import win_budget as budget


BUSY = """
import ctypes as c
import os
import sys
import time
mask, system = c.c_size_t(), c.c_size_t()
if not c.windll.kernel32.GetProcessAffinityMask(c.c_void_p(-1), c.byref(mask), c.byref(system)):
    raise c.WinError()
print(mask.value, sys.argv[1], os.environ["GAMECUE_TEST"])
print("stderr-test", file=sys.stderr)
end = time.perf_counter() + 1.2
while time.perf_counter() < end:
    pass
"""


@unittest.skipUnless(os.name == "nt", "Windows job objects required")
class BudgetTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)
        self.parent_mask = budget._affinity(budget.win.GetCurrentProcess())

    def tearDown(self):
        self.assertEqual(budget._affinity(budget.win.GetCurrentProcess()), self.parent_mask)

    def invoke(self, script, **settings):
        return budget.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", script, "quoted 测试"],
                          cwd=self.cwd, env={**os.environ, "GAMECUE_TEST": "isolated"}, **settings)

    def test_caps(self):
        duty = {}
        for cores, share in ((4, 1), (2, 1), (1, 1), (1, .5), (1, .25)):
            proc, info = self.invoke(BUSY, cores=cores, share=share, timeout=10)
            print(f"{cores} x {share}: mask={info['affinityMask']:#x}, rate={info['cpuRate']}, "
                  f"cap={info['capCores']}, duty={info['dutyCores']}, cpuUs={info['cpuUs']}, wallUs={info['wallUs']}")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            mask = info["affinityMask"]
            self.assertEqual(proc.stdout.strip(), f"{mask} quoted 测试 isolated")
            self.assertEqual(proc.stderr.strip(), "stderr-test")
            self.assertEqual(mask, info["jobAffinityMask"])
            self.assertEqual(mask, sum(1 << n for n in info["logicalIds"]))
            self.assertEqual(mask.bit_count(), cores)
            self.assertEqual(sum(bool(m & mask) for m in info["coreMasks"]), cores)
            self.assertEqual(info["cpuRate"], int(10000 * share * cores / info["logicalCpus"]))
            self.assertEqual(info["cpuUs"], info["kernelUs"] + info["userUs"])
            self.assertAlmostEqual(info["dutyCores"], info["cpuUs"] / info["wallUs"], places=6)
            # A single busy thread cannot saturate multiple CPUs. The fractional
            # cases should show distinct throttling even over this short window.
            duty[cores, share] = info["dutyCores"]
            self.assertAlmostEqual(info["dutyCores"], share, delta=.15)
        self.assertLess(duty[1, .25], duty[1, .5] * .8)
        self.assertLess(duty[1, .5], duty[1, 1] * .8)

    def test_failure_before_resume(self):
        marker = self.cwd / "must-not-run"
        with patch.object(budget.kernel, "AssignProcessToJobObject", return_value=0), self.assertRaises(OSError):
            self.invoke("open('must-not-run', 'w').close()", cores=1)
        self.assertFalse(marker.exists())
        for args in ({"cores": 3}, {"cores": 1, "share": 0}, {"cores": 1, "timeout": -1}):
            with self.assertRaises(ValueError):
                self.invoke("pass", **args)

    def test_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.invoke("import time; time.sleep(5)", cores=1, timeout=.1)


if __name__ == "__main__":
    unittest.main()
