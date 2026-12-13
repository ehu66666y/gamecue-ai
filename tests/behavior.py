"""Reproduce the shipped behavior profile and exercise the CSV boundary without an engine."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from gamecue_fit import behavior as b


class BehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = b.read_rows(b.EXAMPLES / "events.csv", True)
        cls.phrases = b.read_rows(b.EXAMPLES / "phrases.csv", False)
        cls.profile, cls.report = b.train(cls.events, cls.phrases)

    def test_export_and_holdout(self):
        self.assertEqual(self.profile, json.loads(b.PROFILE.read_text(encoding="utf-8")))
        for key, width in [("help", 26), *[(axis, 15) for axis in b.AXES]]:
            head = self.profile["help"] if key == "help" else self.profile["axes"][key]
            self.assertEqual(len(head["weights"]), width)
            self.assertTrue(all(type(w) is int and -127 <= w <= 127 for w in head["weights"]))
            self.assertGreater(head["scale"], 0)
        self.assertEqual(self.report["validation"], {
            "events": 10, "tp": 4, "fp": 1, "tn": 5, "fn": 0, "phrases": 12,
            "mae": {"intensity": 0.023775, "urgency": 0.014, "spatialDelta": 0.032215},
        })
        known_miss = b.behavior("0:need|830:look_back|1330:retry")
        self.assertIn((known_miss, [0]), self.events["validation"])
        self.assertGreaterEqual(b.score(self.profile["help"], known_miss), 0.5)

    def test_holdout_does_not_fit(self):
        events = dict(self.events, validation=[(x, [1-y[0]]) for x, y in self.events["validation"]])
        phrases = dict(self.phrases, validation=[(x, [0, 0, 0]) for x, _ in self.phrases["validation"]])
        changed, report = b.train(events, phrases)
        self.assertEqual(changed, self.profile)
        self.assertNotEqual(report["validation"], self.report["validation"])

    def test_wording(self):
        self.assertEqual(b.modulate(self.profile, b.wording("unknown knowledge")), [0.5, 0.5, 0])
        self.assertAlmostEqual(b.modulate(self.profile, b.wording("慢慢靠近"))[2], 0.718523508)
        self.assertEqual(b.modulate(self.profile, b.wording("Step back NOW!"))[1], 1)
        for text in ["一下，快点，马上用力！", "slowly gently carefully", "move much closer!", "退后很多"]:
            power, urgency, delta = b.modulate(self.profile, b.wording(text))
            self.assertTrue(0 <= power <= 1 and 0 <= urgency <= 1 and -1 <= delta <= 1)

    def test_dense_custom_phrases_stay_finite(self):
        x = b.wording(" ".join(group[0] for group in b.WORDS))
        self.assertEqual(x, [1] * 15)
        head = b.fit([(x, [1.0])], 0, False)
        self.assertAlmostEqual(b.score(head, x), 1.0, delta=0.001)

    def test_events(self):
        self.assertEqual(b.behavior("0:need|3000:pause")[-2:], [1, 0])
        self.assertEqual(b.behavior("0:need|149:pause")[-1], 1)
        self.assertEqual(b.behavior("0:need|150:pause")[-1], 0)
        for seq in ["0:need", "0:none|2:retry", "0:need|3001:retry", "8:need|40:pause",
                    "0:pause|9:retry|8:pause", "0:need|-1:pause", "0:need" + "|1:pause" * 32]:
            with self.subTest(seq=seq), self.assertRaises(ValueError):
                b.behavior(seq)

    def _read(self, text, events=False):
        def source(**kwargs):
            return io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), **kwargs)
        with patch.object(Path, "open", side_effect=source):
            return b.read_rows(Path("test.csv"), events)

    def test_csv(self):
        header = '\ufeffsplit,text,intensity,urgency,spatialDelta\r\ntrain,"gently, now",0,1,-1\r\n'
        row = "validation,慢慢靠近,0.5,0.2,0.7\r\n"
        self.assertEqual(self._read(header + row)["train"][0][1], [0, 1, -1])
        for bad in ["", 'validation,"GENTLY,  NOW",0,0,0', "train2,bad,0,0,0",
                    "validation,bad,1.1,0,0", "validation,bad,0,0,-1.1", "validation,bad,0,nan,0",
                    "validation,<b>test,0,0,0", "validation," + "𠮷" * 81 + ",0,0,0"]:
            with self.subTest(row=bad), self.assertRaises(ValueError):
                self._read(header + bad)
        duplicate = "split,events,wantHelp\ntrain,0:need|10:pause,1\nvalidation,00:need|010:pause,0"
        with self.assertRaisesRegex(ValueError, "leakage"):
            self._read(duplicate, True)


if __name__ == "__main__":
    unittest.main()
