"""Source checkout entry point. Use the checked-in Developer kit without modifying or copying it."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "overlay"), str(HERE.parents[1] / "next/Developer/adaptation")]
import swap

if __name__ == "__main__":
    raise SystemExit(swap.main())
