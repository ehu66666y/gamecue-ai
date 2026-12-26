"""Exercise separated predicates, quoted withdrawals and cleft revisions."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from predicate_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "2da3edb6098dd9f6ab5bd5875a99aa612bc43c4fb2445f711ecde94745431546")
