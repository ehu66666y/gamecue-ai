"""Stage the optional Glasshouse teaching scene and build a local offline edition."""
import argparse
from base64 import b64encode
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
AREA = ROOT/".artifacts/coop09-glasshouse"
DEFAULT = AREA/"project"
OUT = ROOT/"dist/0.9-lab"
sys.path.insert(0,str(ROOT/"scripts"))
from package_playground import FONT_HASH, PRESET, verified, run

CONFIG = """config_version=5
[application]
config/name="Glasshouse · Teaching scene"
run/main_scene="res://glasshouse/glasshouse.tscn"
[display]
window/size/viewport_width=1280
window/size/viewport_height=800
window/stretch/mode="canvas_items"
window/stretch/aspect="keep"
[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
"""

HELP = """# Glasshouse · 玻璃温室

**A small teaching example / 简单教学示例** · GameCue AI · LSM · Ehu Dynamics

Open index.html in the offline Web archive with a desktop WebGL 2 browser.
In the source archive import project.godot in Godot 4.8 and press F5.
No account, model download, service, network or permission required.

Press H to share a direction. Raise the blind with B. Wait for both stewards to see the fruit.
Press V to preview and C to allow two requests. Only one basket moves. Press Esc before it arrives.
T changes the target. P changes permission. S saves an in-memory checkpoint. L restores it
without resuming work. R resets. Z changes language. M enables the optional chime.

解压网页版后，用支持 WebGL 2 的桌面浏览器直接打开 index.html。
源码版用 Godot 4.8 导入 project.godot，按 F5。无需联网、账号、额外权重或后台服务。

按 H 传递方位，按 B 升起遮帘。等两人都看清后按 V 预览，按 C 确认两人同时申请。
只有一只吊篮能出发。试试在它碰到橘子前按 Esc。T 换目标，P 改权限，
S 临时存档，L 读档，R 重开，Z 切换中英文，M 开关提示音。读档不会续跑旧动作。

Only two viewpoints, two items and local rules. This is a controlled illustration of one
interaction. It does not measure language accuracy, physics at scale or real-world robotics.
The adjacent studies use different inputs and report their own limitations.

这里只用两个视角、两枚果实和本地规则讲清一个交互流程。请用目标应用自己的数据另测
语言理解、复杂物理和负载。示例未连接真实设备。

AI assisted portions of code, test design and optimization, and visual illustration.
部分代码、测试流程设计与优化、绘图使用了 AI。详见随包的许可证和声明。
"""


def inputs():
    files = {"project.godot":CONFIG.encode(),"README.md":HELP.encode()}
    for name in ("LICENSE","NOTICE"):
        files[name]=(ROOT/name).read_bytes()
    for base in ("claims","evidence","budget","glasshouse"):
        for file in (HERE/base).glob("*.gd"):
            files[base+"/"+file.name]=file.read_bytes()
    for name in ("glasshouse/glasshouse.tscn","glasshouse/checks/run.gd","budget/bursts/burst_budget.gd"):
        files[name]=(HERE/name).read_bytes()
    # Include only the v0.8 runtime scripts the example actually imports.
    queue=[(k,v) for k,v in files.items() if k.endswith(".gd")]
    while queue:
        key,data=queue.pop()
        for ref in re.findall(r'preload\("([^"]+\.gd)"\)',data.decode()):
            rel=ref[6:] if ref.startswith("res://") else (Path(key).parent/ref).as_posix()
            if rel in files:
                continue
            if not rel.startswith("addons/gamecue_ai/") or ".." in rel:
                raise ValueError("Unexpected import "+rel)
            files[rel]=(ROOT/"godot"/rel).read_bytes()
            queue.append((rel,files[rel]))
    return files


def stage(folder,files,managed=False):
    # Never replace user edits in a staged copy.
    folder.mkdir(exist_ok=True,parents=True)
    index=AREA/"managed.json"
    previous=json.loads(index.read_text("utf8")) if managed and index.exists() else {}
    hashes={}
    for name,data in files.items():
        dst=folder/name
        hashes[name]=hashlib.sha256(data).hexdigest()
        if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() not in (previous.get(name),hashes[name]):
            raise ValueError(f"Edited file in staged project. Keep a copy and use --stage with a fresh directory: {name}")
        dst.parent.mkdir(exist_ok=True,parents=True)
        if not dst.exists() or dst.read_bytes()!=data:
            dst.write_bytes(data)
    if managed:
        index.write_text(json.dumps(hashes,indent=2),encoding="utf8")


def acceptance(engine,folder):
    check = subprocess.run([engine,"--headless","--fixed-fps","60","--path",folder,"--script",
                            "res://glasshouse/checks/run.gd"],capture_output=True,timeout=70)
    text=(check.stdout+check.stderr).decode("utf8","replace")
    if check.returncode or "GLASSHOUSE_OK" not in text or "stale_writes=0" not in text or "ERROR:" in text:
        raise RuntimeError(text[-1800:])
    print(*(line for line in text.splitlines() if "GLASSHOUSE" in line),sep="\n")


def archive(path,files):
    path.parent.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(path,"w") as package:
        for name,data in sorted(files.items()):
            item=zipfile.ZipInfo(name,(2026,12,15,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            package.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with zipfile.ZipFile(path) as package:
        if set(package.namelist())!=set(files) or package.testzip() is not None or any(
                package.read(k)!=v for k,v in files.items()):
            raise ValueError("Archive verification failed")
    print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())


def web_build(files,godot,font,templates,output):
    known=json.loads((ROOT/"native/sources.json").read_text("utf8"))
    vendor=templates.resolve().parent
    with zipfile.ZipFile(verified(templates, known["windows.tpz"]["sha256"])) as bundle:
        raw = bundle.read("templates/web_nothreads_release.zip")
    with zipfile.ZipFile(io.BytesIO(raw)) as template:
        engine = template.read("godot.js").decode().replace("</script", r"<\/script")
        # Godot's PWA update probe rejects on file:// origins. This portable build has no PWA.
        probe = '"serviceWorker"in navigator'
        if engine.count(probe) != 2:
            raise ValueError("Review the service-worker hooks in this template")
        engine = "// LSM: skip PWA checks on file URLs. See Godot-LICENSE.txt.\n" + engine.replace(
            probe, '(location.protocol!=="file:"&&"serviceWorker"in navigator)')
        # WebAudio worklets normally live next to the server's loader. A file URL
        # has no server and browsers give this page an opaque origin.
        # Keep the two pinned scripts byte-identical in embedded data URLs.
        for suffix in ("audio.worklet.js", "audio.position.worklet.js"):
            location = "return `${loadPath}." + suffix + "`;"
            if engine.count(location) != 1:
                raise ValueError("Check how this Godot release locates " + suffix)
            data = b64encode(template.read("godot." + suffix)).decode("ascii")
            local = "return 'data:text/javascript;base64," + data + "';"
            engine = engine.replace(location, local)
        engine = "// LSM: load the original WebAudio processors from embedded data URLs.\n" + engine
        wasm = template.read("godot.wasm")
    notices={name:files[name] for name in ("LICENSE","NOTICE","README.md")}
    notices["NotoSansSC-OFL.txt"]=(ROOT/"docs/brand/NotoSansSC-OFL.txt").read_bytes()
    for name in ("Godot-LICENSE.txt","Godot-COPYRIGHT.txt"):
        key="licenses/"+name
        notices[name]=verified(vendor/key,known[key]["sha256"]).read_bytes()
    with tempfile.TemporaryDirectory(dir=AREA) as tmp:
        project=Path(tmp)/"project"
        stage(project,files)
        bundled=project/"fonts/GameCueSC.otf"
        bundled.parent.mkdir()
        shutil.copyfile(verified(font,FONT_HASH),bundled)
        (project/"export_presets.cfg").write_bytes(PRESET.encode())
        run(godot,project,"--import")
        with (project/"project.godot").open("a",encoding="utf8") as settings:
            settings.write('\n[gui]\ntheme/custom_font="res://fonts/GameCueSC.otf"\n')
        pack=Path(tmp)/"gamecue.pck"
        run(godot,project,"--export-pack","Web",pack)
        html=(HERE/"glasshouse/player.html").read_text("utf8")
        for name, data in (("ICON", (ROOT / "docs/brand/gamecue.svg").read_bytes()),
                           ("PACK", pack.read_bytes()), ("WASM", wasm)):
            html = html.replace("@" + name + "@", b64encode(data).decode("ascii"))
        html = html.replace("@ENGINE@", engine).replace("\r\n", "\n").replace("\r", "\n")
        # Only our two pinned inline blocks should execute. Hash their exact
        # HTML-parser text, including the leading and trailing line breaks.
        blocks = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
        if len(blocks) != 2 or html.count("@SCRIPTS@") != 1:
            raise ValueError("Unexpected launcher scripts")
        hashes = [b64encode(hashlib.sha256(block.encode()).digest()).decode("ascii") for block in blocks]
        html = html.replace("@SCRIPTS@", " ".join(f"'sha256-{digest}'" for digest in hashes))
        archive(output,{**notices,"index.html":html.encode()})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path)
    p.add_argument("--stage",type=Path,default=DEFAULT)
    p.add_argument("--out",type=Path,default=OUT)
    p.add_argument("--check",action="store_true")
    p.add_argument("--zip",action="store_true")
    p.add_argument("--web",action="store_true")
    p.add_argument("--font",type=Path)
    p.add_argument("--templates",type=Path,default=ROOT/".artifacts/vendor/windows.tpz")
    opt=p.parse_args()
    if (opt.check or opt.web) and not opt.engine:
        p.error("Supply --engine for engine tests and web builds.")
    if opt.web and not opt.font:
        p.error("Supply the approved --font for the bilingual web build.")
    AREA.mkdir(parents=True,exist_ok=True)
    files=inputs()
    stage(opt.stage,files,opt.stage.resolve()==DEFAULT.resolve())
    if opt.check:
        acceptance(opt.engine.resolve(),opt.stage)
    if opt.zip:
        archive(opt.out/"GameCueAI-Glasshouse-Godot.zip",files)
    if opt.web:
        web_build(files,opt.engine.resolve(),opt.font,opt.templates,opt.out/"GameCueAI-Glasshouse-Offline.zip")


if __name__=="__main__":
    main()
