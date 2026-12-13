"""Developer-only input checker. Network transfers require the explicit --fetch switch."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "native/sources.json").read_text("utf-8"))


def verify(path, name):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SOURCES[name]["sha256"]:
            raise ValueError("SHA-256 mismatch: " + name)


def prepare(vendor, tier, fetch):
    for name, record in SOURCES.items():
        if tier == "offline" and not (name == "windows.tpz" or name.startswith("licenses/Godot-")):
            continue
        if tier == "intent" and name.startswith(("qwen", "licenses/Qwen")):
            continue
        target = vendor / name
        if not target.resolve().is_relative_to(vendor):
            raise ValueError("Invalid build asset path")
        if not target.exists() and fetch:
            target.parent.mkdir(parents=True, exist_ok=True)
            print("Fetching", name, flush=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as work:
                candidate = Path(work) / "download"
                with urllib.request.urlopen(record["url"], timeout=150) as response, candidate.open("xb") as out:
                    if not response.geturl().startswith("https://"):
                        raise ValueError("Only HTTPS asset sources are supported.")
                    shutil.copyfileobj(response, out, 1024 * 1024)
                verify(candidate, name)
                candidate.rename(target)
        else:
            verify(target, name)
        print("Verified", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--vendor", type=Path, default=ROOT / ".artifacts/vendor")
    parser.add_argument("--tier", choices=("offline", "intent", "generate"), default="generate")
    parser.add_argument("--fetch", action="store_true", help="Download missing files using native/sources.json")
    options = parser.parse_args()
    prepare(options.vendor.resolve(), options.tier, options.fetch)
