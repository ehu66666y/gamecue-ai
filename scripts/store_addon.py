"""Build the self-contained Godot Asset Library ZIP from the local checkout."""
import argparse
from configparser import ConfigParser
import io
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "addons/gamecue_ai/"
SCENE = "examples/first_scene/first_scene.tscn"
SCRIPTS = (
    "adaptive", "adaptive_review", "refined", "turn_model", "turn_guard", "review_cache", "scope",
    "grounded", "role_signals", "role_data", "scene_turns", "scene_data", "command_language", "live_commands",
    "scene_reference", "attribute_evidence",
    "perception", "perception_sensor_2d", "review_client", "review_wire", "review_coordinator", "review_plan",
    "studio", "studio_plugin", "actor_journal",
    "affordances", "approach", "behavior_heads", "bundle", "client", "control_access",
    "control_checks", "crowd", "cuepack", "cuepack_schema", "frame_policy", "interaction", "local_reader",
    "micro_motion", "motion_clips", "motion_timeline", "nav_approach_3d", "plugin", "requests", "rules",
    "side_dialogue", "smart_object", "spatial_choice", "specialists",
    "examples/first_scene/first_scene", "examples/first_scene/ferry_art",
)


def _read(path):
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected a regular source file: {path}")
    data = path.read_bytes()
    if not data.strip() or b"\0" in data:
        raise ValueError(f"Invalid text asset: {path}")
    data.decode("utf-8")
    return data


def sources():
    """Explicit allowlist. Never package a developer's local project, fixtures or native runtime."""
    base = ROOT / "godot" / PREFIX
    names = ["plugin.cfg", "README.md", "LICENSE.md", "NOTICE.md", SCENE]
    for stem in SCRIPTS:
        names.extend((stem + ".gd", stem + ".gd.uid"))
    files = {PREFIX + name: _read(base / name) for name in names}
    files[PREFIX + "icon.svg"] = _read(ROOT / "docs/brand/gamecue.svg")
    config = ConfigParser(interpolation=None)
    config.read_string(files[PREFIX + "plugin.cfg"].decode("utf8"))
    if config.get("plugin", "script", fallback="").strip('"') != "studio_plugin.gd":
        raise ValueError("Missing GameCue editor plugin entry point.")
    for name, data in files.items():
        if name.endswith((".gd", ".tscn")):
            for ref in re.findall(rb'(?:preload\(|path=)"res://([^"]+)"', data):
                if ref.decode() not in files:
                    raise ValueError(f"Missing dependency {ref!r} required by {name}")
    return files


def _check(archive, expected):
    if sorted(archive.namelist()) != sorted(expected):
        raise ValueError("Addon ZIP contents differ from the store allowlist.")
    for info in archive.infolist():
        data = expected[info.filename]
        if info.external_attr >> 16 != 0o100644 or info.file_size != len(data) or archive.read(info) != data:
            raise ValueError(f"Unexpected file in store ZIP: {info.filename}")


def verify(path: Path) -> bool:
    """Compare the exact ZIP entries and bytes to this checkout, without extracting files."""
    with zipfile.ZipFile(path) as archive:
        _check(archive, sources())
    return True


def build(output: Path) -> Path:
    """Write a new archive. Keep any existing file intact."""
    output = Path(output)
    files = sources()
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(payload) as archive:
        _check(archive, files)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as target:
        target.write(payload.getbuffer())
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Path to a new ZIP archive.")
    args = parser.parse_args()
    try:
        print(build(args.output))
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
