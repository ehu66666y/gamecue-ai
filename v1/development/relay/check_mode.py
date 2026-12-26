"""Keep mode qualifiers and requests separate."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from mode_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "249289cff830512e70fca9e2fa380af73a388425297967f5d56c336f2529de32")
