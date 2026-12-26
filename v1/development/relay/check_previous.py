"""Score explicit withdrawals of the previous order and its non-command foils."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from previous_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "fc9a456cdd3aba2c0641b0c46961befe1c57945aa583f68f778644fd3291da3a")
