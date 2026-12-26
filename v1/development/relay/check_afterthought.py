"""Check the final clause with and without punctuation."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_relay
from afterthought_cases import freeze


if __name__ == "__main__":
    check_relay.main(freeze, "c66b5231e2c9416a6033cf85a3d2298258adc84795a2c49f60a699b9d5db424d")
