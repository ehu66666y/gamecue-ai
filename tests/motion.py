"""Check the local curve importer without Godot, CUDA or third-party modules."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
from motion import fit
from data import read


class MotionTests(unittest.TestCase):
    def source(self, rows, filename="takes.csv"):
        path = self.folder / filename
        path.write_text("clip,take,ms,ear.left\n" + rows, encoding="utf-8")
        return path

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_reference(self):
        root = ROOT / "examples/motion"
        bank, report = fit(root / "gestures.csv", root / "check.csv")
        self.assertEqual(read(ROOT / "godot/data/edge/clips.json"), bank)
        self.assertEqual(600, bank["clips"][0]["durationMs"])
        self.assertEqual(3, report["clips"][0]["takes"])
        for stats in report["clips"][0]["channels"].values():
            self.assertLessEqual(stats["gridMaxAbs"], .015)
            self.assertEqual(8, stats["checkSamples"])

    def test_one_vote_per_take(self):
        source = self.source("peer,a,0,0\npeer,a,1000,.6\npeer,b,0,0\npeer,b,2000,.8\n"
                             "peer,c,0,0\npeer,c,100,-.5\npeer,c,150,-.9\npeer,c,300,-1\n")
        bank, _ = fit(source)
        clip, = bank["clips"]
        self.assertEqual(1000, clip["durationMs"])
        curve, = clip["channels"]
        self.assertEqual("ear.left", curve["name"])
        self.assertEqual([{"ms": 0, "value": 0}, {"ms": 1000, "value": .6}], curve["keys"])

    def test_holdout_cannot_move_curve(self):
        source = self.source("clip,x,0,0\nclip,x,500,1\n")
        expected, _ = fit(source)
        check = self.source("clip,y,0,0\nclip,y,500,-1\n", "check.csv")
        actual, report = fit(source, check)
        self.assertEqual(expected, actual)
        self.assertEqual(2, report["clips"][0]["channels"]["ear.left"]["checkMaxAbs"])
        with self.assertRaises(ValueError):
            fit(source, source)
        with self.assertRaises(ValueError):
            fit(source, self.source("clip,y,0,0\nclip,y,500,1\n", "dup.csv"))

    def test_shared_peak_is_optional(self):
        text = "clip,take,ms,lid,nod\n"
        for tag, t in (("early", 220), ("middle", 300), ("late", 380)):
            for ms, height in ((0, 0), (t-60, 0), (t, 1), (t+60, 0), (600, 0)):
                text += f"welcome,{tag},{ms},{height},{height*.25}\n"
        path = self.folder / "blink.csv"
        path.write_text(text, encoding="utf-8")
        raw, _ = fit(path, hz=100, tolerance=.01)
        aligned, _ = fit(path, hz=100, tolerance=.01, align_peak="lid")
        def peaks(bank):
            return [max(key["value"] for key in track["keys"]) for track in bank["clips"][0]["channels"]]
        self.assertLess(peaks(raw)[0], .5)
        self.assertEqual(peaks(aligned), [1, .25])
        with self.assertRaises(ValueError):
            fit(self.source("clip,x,0,0\nclip,x,500,1\n"), align_peak="ear.left")

    def test_shared_clock_preserves_event_order(self):
        data = "clip,take,ms,lid,nod\n"
        for name, peak in (("early", 220), ("middle", 300), ("late", 380)):
            # The nod lands halfway between the blink and the end of each take.
            data += f"g,{name},0,0,0\ng,{name},{peak},1,0\ng,{name},{(peak+600)//2},0,.25\ng,{name},600,0,0\n"
        path = self.folder / "staggered.csv"
        path.write_text(data, encoding="utf-8")
        bank, report = fit(path, hz=100, tolerance=.01, align_peak="lid")
        self.assertEqual(report["alignPeak"], "lid")
        tracks = bank["clips"][0]["channels"]
        self.assertEqual([max(track["keys"], key=lambda key: key["value"])["ms"] for track in tracks],
                         [300, 450])
        with self.assertRaises(ValueError):
            fit(self.source("clip,x,0,0\nclip,x,80,-1\nclip,x,120,1\nclip,x,200,0\n"), align_peak="ear.left")

    def test_reject_bad_values(self):
        for bad in ("x,a,0,1", "x,a,0,0\nx,a,0,1", "x,a,0,0\nx,a,1,nan", "x,a,0,0\nx,a,1,1.1",
                    "x,a,1,1\nx,a,2,0", "x,a,0,1\nx,a,60001,0", "../x,a,0,1\n../x,a,1,0"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fit(self.source(bad))


if __name__ == "__main__":
    unittest.main()
