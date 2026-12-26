"""Add an offline scene check without changing the pinned replay program."""
from pathlib import Path


GUIDES = {
    "LESSON.md": (
        "Choose an installed host below.",
        "Before installing a host, run `python -I -B -S validate.py` here to check `lesson.json`. "
        "Use `python -I -B -S validate.py --scene mine.json` for your copy. Add `--json` for CI. "
        "Exit code 0 means the scene and case format passed. This check never scores a reply or "
        "writes files. Each item has a separate `label` and up to 16 entries in `names`. "
        "Repeating the label in `names` uses a slot. If you exceed the limit, the check identifies "
        "the world and item, then points to the first exact repeats of the label or another alias. "
        "Indexes start at zero. Edit your copy and try again."
    ),
    "LESSON.zh-CN.md": (
        "选择已安装的宿主。",
        "无需安装宿主。在这里运行 `python -I -B -S validate.py` 检查 `lesson.json`，"
        "或用 `python -I -B -S validate.py --scene mine.json` 检查自己的副本。"
        "加 `--json` 可供 CI 读取。退出码 0 表示场景和用例格式通过，检查不评分、不写文件。"
        "每件物品的 `label` 单独填写，`names` 最多 16 项。把显示名再写入 `names` 也会占一个名额。"
        "超限时会指出场景、物品，以及首次与显示名或其他别名完全重复的位置，下标从 0 开始。"
        "请自行修改副本后重试。"
    ),
}


def install(files, sdk, replace):
    name = sdk + "validate.py"
    if any(path.casefold() == name.casefold() for path in files):
        raise ValueError("Overlapping module " + name)
    # The builder already verified the baseline ledger. Copy only its data checks,
    # never host launch code, imports or paths from a scene author's project.
    source = files[sdk + "run.py"].decode()
    checks = source[source.index("ROUTES = "):source.index("def load(path):")]
    checks += source[source.index("def plain(text):"):source.index("def engine_run(")]
    files[name] = Path(__file__).with_name("validate.py.in").read_bytes()
    replace(files, name, "# REPLAY_CHECKS", checks.rstrip())
    replace(files, name,
            'require(isinstance(names,list) and len(names)<=16 and all(plain(t) for t in names),\n'
            '                    "up to 16 aliases per item, in addition to label")',
            'validate_names(key, item, names)')
    for guide, (anchor, paragraph) in GUIDES.items():
        replace(files, sdk + guide, "next/build.py --out", "v1/build.py --out")
        replace(files, sdk + guide, anchor, paragraph + "\n\n" + anchor)
