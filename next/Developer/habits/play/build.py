"""Copy The Third Chime into a new standalone Godot 4.8 project."""
import argparse
from pathlib import Path
import secrets
import shutil

HERE = Path(__file__).resolve().parent
DEFAULT_KIT = HERE.parents[1] / "DevKit"
SAMPLE = ("chime.tscn", "chime.gd", "chime_actor.gd", "chime_ledger.gd", "chime_slot.gd")
CORE = ("story_advisor.gd", "story_worker.gd", "gesture_recollection.gd", "gesture_player.gd",
        "gesture_weights.gd", "local_story_wire.gd", "LICENSE.txt", "NOTICE.txt")
OPTIONAL = {
    "gesture_direction.gd": HERE.parents[1] / "direction/runtime",
    "gesture_habits.gd": HERE.parent / "runtime",
    "gesture_retention.gd": HERE.parent / "retention/runtime",
}


def build(kit, out, *, copyfile=shutil.copyfile):
    """One allowlist for the tutorial and its disposable test project. Never modify the kit."""
    kit = kit.resolve(strict=True)
    core = kit / "Godot/addons/gamecue_reader"
    reader = out / "addons/gamecue_reader"
    source = kit / "Godot/samples"
    target = out / "samples"
    copies = {reader / name: core / name for name in CORE}
    for name, folder in OPTIONAL.items():
        copies[reader / name] = folder / name if (folder / name).is_file() else core / name
    for part in ("actor", "ink", "art", "page"):
        name = f"lantern_{part}.gd"
        copies[target / name] = source / name
    for name in SAMPLE:
        copies[target / name] = HERE / "sample" / name
    copies[target / "studio.gch"] = HERE.parent / "studio/studio.gch"
    for part in ("acting", "gesture"):
        copies[out / f"NOTICE-{part}.txt"] = kit / part / "NOTICE"
    for path in copies.values():
        if not path.is_file():
            raise FileNotFoundError(f"Missing required input {path}")
    out.mkdir(parents=True, exist_ok=False)
    target.mkdir()
    reader.mkdir(parents=True)
    for dest, src in copies.items():
        copyfile(src, dest)
    # A separate OS save directory per installation, stable across restarts.
    (out / "project.godot").write_text(f"""config_version=5
[application]
config/name="The Third Chime"
config/use_custom_user_dir=true
config/custom_user_dir_name="GameCueChime-{secrets.token_hex(12)}"
run/main_scene="res://samples/chime.tscn"

[display]
window/size/viewport_width=1440
window/size/viewport_height=810

[rendering]
renderer/rendering_method="gl_compatibility"
""", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=DEFAULT_KIT, help="path to DevKit")
    parser.add_argument("--out", type=Path, required=True, help="new folder for the project")
    args = parser.parse_args()
    try:
        build(args.kit, args.out)
    except FileExistsError:
        parser.error("Choose a new --out directory. Existing directories are never merged.")
    except OSError as error:
        parser.error(str(error))
    print(args.out.resolve() / "project.godot")
