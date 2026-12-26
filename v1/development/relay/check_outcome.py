"""Contrast sequences, single repetitions and conflicting capabilities."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from outcome_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "ba38e0dde5cdb50b07be13c48eb61908b4c8a071adb1338599549aea6423a6f7")
