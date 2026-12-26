"""Check whether a revised verb or target has its own supporting evidence."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from resumption_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "4f09a48b9a327cfd0eeef71dc7bd4ae312711e7eee64533254069e41e7d30d6f")
