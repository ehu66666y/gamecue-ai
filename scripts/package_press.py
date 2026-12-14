"""Assemble a bilingual press kit from an explicit list of public files."""
import struct
import xml.etree.ElementTree as ET
import zipfile

from package_fitted import ROOT, VERSION, checked

BRAND = "docs/brand/"
ART = "docs/experiments/"


def dimensions(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR":
        return struct.unpack_from(">II", data, 16)
    if data.startswith(b"\xff\xd8"):
        i = 2
        while i + 9 < len(data) and data[i] == 255:
            if data[i + 1] in (192, 193, 194):
                h, w = struct.unpack_from(">HH", data, i + 5)
                return w, h
            i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    raise ValueError("Unknown image header")


def package():
    sizes = {BRAND + "gamecue.png": (512, 512)}
    files = {"LICENSE", "NOTICE", "AUTHORS.md", "docs/LAUNCH.md", BRAND + "README.md",
             BRAND + "gamecue.svg", ART + "render.py", ART + "110-turns.md",
             ART + "110-turns.zh-CN.md", "godot/addons/gamecue_ai/README.md",
             "godot/addons/gamecue_ai/LICENSE.md", "godot/addons/gamecue_ai/NOTICE.md"}
    for lang in ("en", "zh"):
        sizes.update({BRAND + f"cover-{lang}.jpg": (1280, 640), BRAND + f"store-{lang}.jpg": (1280, 720),
                      BRAND + f"first-{lang}.png": (1280, 720), BRAND + f"habit-{lang}.png": (1000, 600)})
        sizes[BRAND + f"shelter-{lang}.png"] = (1280, 720)
        for topic in ("commands", "context", "batches"):
            files.add(f"benchmarks/digest08/{topic}-{lang}.svg")
        files.update({ART + f"110-{kind}-{lang}.svg" for kind in ("misses", "paired")})
    output = ROOT / "dist" / VERSION / f"GameCueAI-Press-{VERSION}.zip"
    output.parent.mkdir(exist_ok=True, parents=True)
    intro = f"""# GameCue AI {VERSION} · Press kit / 媒体资料

[Media and captions / 素材与图注](docs/brand/README.md) · [Credits / 署名](AUTHORS.md)

[Rain Shelter](docs/brand/shelter-en.png) is a deliberately small teaching scene about a character’s changing view.
The 0.8 charts cover [first answers](benchmarks/digest08/commands-en.svg),
[model choices](benchmarks/digest08/context-en.svg) and [frame cost](benchmarks/digest08/batches-en.svg).
The tests use synthetic prompts or scripted inputs. Get raw data and offline verification in
[Edge Study](https://github.com/ehu66666y/gamecue-ai/releases/download/v{VERSION}/GameCueAI-Edge-Study-{VERSION}.zip).
These exercises cannot establish accuracy in another game or on physical equipment.

[雨亭](docs/brand/shelter-zh.png)是为讲解角色视野变化而刻意简化的教学场景。
0.8 的图表分别展示[首次判断](benchmarks/digest08/commands-zh.svg)、
[模型与场景对照](benchmarks/digest08/context-zh.svg)及[帧开销](benchmarks/digest08/batches-zh.svg)。
这些实测使用合成句或脚本输入，不能代表其他游戏或真实设备的准确率。
另可下载[原始数据与离线复算工具](https://github.com/ehu66666y/gamecue-ai/releases/download/v{VERSION}/GameCueAI-Edge-Study-{VERSION}.zip)。

The [Godot submission record](docs/LAUNCH.md) documents **0.6.1** at submission time.
Its download link points to the 0.6.1 add-on. The record makes no claim about
the current review status or a {VERSION} store submission.
The [110-turn study](docs/experiments/110-turns.md) uses **0.6.0** data.

[Godot 送审记录](docs/LAUNCH.md)保留 **0.6.1** 提交时的状态和该版下载链接。
请勿据此推断当前审核进度或 {VERSION} 的上架情况。
[110 句实验复盘](docs/experiments/110-turns.zh-CN.md)使用 **0.6.0** 的数据。
"""
    contents = {"README.md": intro.encode("utf-8")}
    for name in sorted(files | sizes.keys()):
        raw = checked(ROOT / name).read_bytes()
        if name in sizes and (dimensions(raw) != sizes[name] or len(raw) > 1_000_000):
            raise ValueError("Unexpected media dimensions or size for " + name)
        if name.endswith(".svg"):
            ET.fromstring(raw)
        if name == "godot/addons/gamecue_ai/README.md":
            raw = raw.replace(b"](examples/", b"](https://github.com/ehu66666y/gamecue-ai/blob/v" +
                              VERSION.encode() + b"/godot/addons/gamecue_ai/examples/")
        contents[name] = raw
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in contents.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as archive:
        if any(archive.read(name) != data for name, data in contents.items()):
            raise RuntimeError("Press kit verification failed")
    print(output.name, len(contents), "files")


if __name__ == "__main__":
    package()
