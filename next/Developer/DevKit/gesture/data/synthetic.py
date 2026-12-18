"""Original, AI-assisted synthetic index-lift examples. No motion capture or user data."""
import argparse
import csv
import io
from pathlib import Path
import random


def make(split):
    # Separate generators and different inputs. Neither set depends on the fitted weights.
    held = split == "heldout"
    rng = random.Random(812077 if held else 270117)
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("emphasis", "pace", "fatigue", "familiarity", "energy", "nuance",
                     "peak", "attack_ms", "hold_ms", "release_ms", "lean"))
    for i in range(96 if held else 192):
        e, p, f, c, v = (round(rng.random(), 5) for _ in range(5))
        # Make the held-out accent reproducible via sequence i+1 and actor seed 17.
        n = ((32768 + 17 * 27719 + i * 40503) & 65535) / 65535 if held else rng.random()
        n = round(n, 7)
        accent = n - 0.5
        stress = e * (0.5 + 0.5 * v)
        slow = f * (1 - p)
        def noise():
            return rng.uniform(-1, 1)

        peak = 0.16 + 0.45 * stress + 0.16 * v + 0.11 * c - 0.08 * f + 0.09 * accent + 0.008 * noise()
        attack = 226 - 94 * p + 28 * slow - 32 * v - 17 * stress + 22 * accent + 3 * noise()
        hold = 103 + 167 * stress + 51 * c - 73 * p + 25 * slow + 53 * accent + 4 * noise()
        release = 315 - 111 * p + 93 * slow - 57 * v + 24 * e - 43 * accent + 4 * noise()
        lean = 0.23 + 0.32 * stress + 0.2 * v + 0.14 * p - 0.08 * f + 0.18 * accent + 0.01 * noise()
        writer.writerow((e, p, f, c, v, n, round(peak, 4), round(attack),
                         round(hold), round(release), round(lean, 4)))
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("train", "heldout"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    with args.out.open("x", encoding="utf8", newline="") as f:
        f.write(make(args.split))
