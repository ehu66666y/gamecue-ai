"""Recount T under its own protocol with the same score checks as S."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from meaning08.check import verify  # noqa: E402


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", required=True, action="store_true")
    parser.parse_args()
    verify(HERE, HERE.parent / "results/2026-12-14-context08", "T",
           plan_hash="7024ddea9c08bc4c5b2bd83c6484f1cd4900ff8dabccd52d7d472e9e332616ee",
           sealed_hash="e78acc1e632a5551ea7e4c0aa3299f71c21e444fb57c1f31ba592b4d6f1cedc2",
           policy_hash="6a43b937e48c2988a899fd4ee498856d7e90d5cc43493fe0d46dab390d386575",
           ballot_hash="6e869cf8464fe63d513467801257ba6713dfff87af3ab71a068e6f6914f3a22e")
