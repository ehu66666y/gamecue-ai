"""Run open development dialogues, checking the full lifetime of each request."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from voice_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "b2a5e8e68beabaf1db27b5199e61f949683be2aed588970aed08c86067997eca")
