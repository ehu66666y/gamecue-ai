"""Exercise source rebuilds, the distribution, integration and historical evidence offline."""
from pathlib import Path
import argparse
import subprocess
import sys

HERE = Path(__file__).resolve().parent
MEASUREMENTS = {
    "4ab": "7c1967efd962470634a6cac045bde2ec63530f447e72050da4a1578455385e6d",
    "4cd": "c5d0e798b1972af565fc62dd182cd56929949d3bdcbb8949c807017ddbe795f6",
}


def check(script, *args):
    print("Checking", script, *map(str, args), flush=True)
    subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8", HERE / script, *args],
                   check=True, timeout=480)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="Pristine 0.9.7 kit from next/build.py")
    parser.add_argument("--out", type=Path, required=True, help="A new temporary folder")
    args = parser.parse_args()
    base = args.base.resolve(strict=True)
    folder = args.out.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    kit = folder / "Developer"
    check("build.py", "--binary", base / "DevKit/Godot/addons/gamecue_reader/speech.bin", "--out", kit)
    check("check_kit.py", "--developer", kit, "--dotnet")
    check("export.py", "--developer", kit, "--out", folder / "packs", "--smoke")
    for test in ("test_kit.py", "speed/test_install.py", "density/test_density.py",
                 "read_cost/test_install.py", "preflight/test_preflight.py",
                 "development/assignments/test_assignments.py"):
        check(test)
    check("gd_lexical/check_scores.py", "--base", base / "DevKit", "--kit", kit / "DevKit")
    check("spatial/test_spatial.py", "--kit", base / "DevKit", "--candidate", kit / "DevKit")
    check("exclusions.py", "--out", folder / "exclusions.json")
    check("grounding/test_grounding.py", "--developer", kit, "--host", "dotnet")
    check("grounding/test_classes.py", "--kit", kit / "DevKit", "--out", folder / "classes")
    check("aspect/test_aspect.py", "--developer", kit)
    for suite in ("permission", "relay", "assignments", "reservations"):
        check(f"development/{suite}/check_{suite}.py", "--developer", kit, "--host", "dotnet",
              "--record", folder / suite)
    for suite in ("replacements", "scope", "previous", "predicates", "resumption", "afterthought", "mode",
                  "outcome", "voices"):
        check(f"development/relay/check_{suite}.py", "--developer", kit, "--host", "dotnet",
              "--record", folder / suite)
    # A failed prospective qualification is immutable. Recompute and compare the
    # entire report here. Acceptance of a *new* reader uses a new frozen trial.
    check("development/vote_study.py", "verify", "--out", HERE / "evidence/operator-votes",
          "--pin", "519a578524f7ec334eb3b61046b0bce49d31c6be6a4cecace96f4aa1d2637a6f")
    check("adaptation/audit.py", "--study", HERE / "evidence/model-swap/m1", "--pin",
          "67ca9810d19714e32d3b46394155e13530a2020daf788cb37996bcc626504f8d")
    check("performance/rehearsal/evaluate.py", "--study", HERE / "evidence/acting/a1", "--pin",
          "5078fb8f78f0c432035ef72ca9302880fc27a7038ab50a1cce72ab6ebeeb53e9")
    check("performance/context_study/preflight.py")
    check("performance/context_study/study.py", "verify", "--study", HERE / "evidence/acting/a2",
          "--pin", "0f995734f428c3051f35505f2e7f6f8edcf282c0eb069a211aa618805a872e7c")
    check("performance/context_study/chart.py")
    check("performance/context_study/transfer.py", "verify", "--study", HERE / "evidence/acting/a3",
          "--pin", "150ddd5cf8c02ae26386746e085ac48eff11c4262ffb25c784663d3e5c426232")
    check("performance/context_study/transfer_chart.py")
    check("performance/context_study/episodes.py", "verify", "--study", HERE / "evidence/acting/a4",
          "--pin", "1943feb9df5beb10a4e624f3a2a6e82973386a905778954312a95b2e29b51016")
    check("performance/context_study/episode_chart.py")
    for name, pin in MEASUREMENTS.items():
        record = HERE / "evidence" / name
        check("series.py", name, "overview", "--study", record / "study", "--pin", pin,
              "--out", record / "charts", "--check")


if __name__ == "__main__":
    main()
