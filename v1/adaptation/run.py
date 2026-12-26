"""Use the exact 1.0 producer in a source checkout without modifying next/Developer."""
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from source_kit import BASE, stage


def main():
    with tempfile.TemporaryDirectory(prefix="gamecue-source-") as temp:
        kit = Path(temp).resolve()
        stage(kit)
        sys.path.insert(0, str(kit))
        import swap
        # Keep all user inputs and destinations relative to the usual
        # Developer location. Only the bundled scripts are staged.
        swap.adapt.HOME = BASE
        return swap.main()


if __name__ == "__main__":
    raise SystemExit(main())
