"""Check old vs new scope on both hosts and the Unity compiler."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from replacement_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "e86c797afe8ee5d2b9bf890b50c334df394dd759f33bed7781f11bec685ce52c")
