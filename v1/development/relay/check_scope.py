"""Read the same replacement with a different pair or with no prior task."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from scope_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "54f615c0fd9a4eeffb1e14a095f7db147b7f93d76c40abca175f6ffad628c33d")
