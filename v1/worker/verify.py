"""Check the sealed Windows workers with real CPU inference in private copies."""
from __future__ import annotations

import argparse
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

if __package__:
    from . import build
else:
    import build


WORKER = "f9d92404184b8b11a94189d7654a7b7b4311b6a490607b65001a9c7356f25d16"
MANIFEST = "67d6cbc599d1da21c1a16662cd1d24c741cd1a6a5995583d19983302396bac87"
ADAPTER = "00e65d069ce26f3db4e2f5e6937c2dc3c12921d45c42502c87aed42a1fa19ab5"
REQUEST = (b'2\t3500\tChoose a gesture.\tThe detective spots the missing key. '
           b'Choice one: nod. Choice two: wave.\n')
check = build.check


def inventory(base, release):
    original = build.original(base)
    worker = release/"GameCueStory"
    data = build.read(worker/"manifest.json", MANIFEST)
    old = (base/"manifest.json").read_bytes()
    check(data == old.replace(original["worker"].encode(), WORKER.encode()), "Changed asset metadata")
    build.check_names(worker, [build.WORKER, "StoryWorker.sha256", "manifest.json", "assets", "Licenses"])
    build.read(worker/build.WORKER, WORKER)
    build.read(release/build.ADAPTER, ADAPTER)
    check((worker/"StoryWorker.sha256").read_bytes() == (WORKER+"\n").encode(), "Changed worker seal")
    licenses = json.loads(build.read(build.HERE/"inputs.json", build.LOCK))["licenses"]
    for name, pins in (("assets", original["assets"]), ("Licenses", licenses)):
        for folder in (base/name, worker/name):
            build.check_names(folder, pins)
            for item, pin in pins.items():
                check(build.digest(folder/item) == pin, "Changed " + item)
    return worker, original["assets"]


def launch(root, cwd, owner=None):
    args = [root/build.WORKER, str(owner or os.getpid())]
    return subprocess.Popen(args, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
                            env=build.environment(cwd))


def receive(child, limit):
    # Bound one complete pipe read even if initialization fails before hello.
    timer = threading.Timer(limit, child.kill)
    timer.start()
    try:
        frame = child.stdout.readline(65)
    finally:
        timer.cancel()
        timer.join()
    check(frame.endswith(b"\n") and len(frame) <= 64, "Missing or malformed worker reply")
    return frame


def send(child, message):
    child.stdin.write(message)
    child.stdin.flush()


def probe(root, cwd, *, old=False):
    start = time.monotonic()
    with launch(root, cwd) as child:
        try:
            hello = receive(child, 15)
            ready = round((time.monotonic()-start)*1000)
            if old and hello == b"fail\tassets\n":
                check(child.wait(timeout=2) == 1, "Unexpected old-worker failure")
                return dict(ready=False, reason="assets")
            check(hello == b"ready\n", f"Startup failed {hello!r}")
            t = time.monotonic()
            send(child, b"1\t"+REQUEST)
            answer = receive(child, 3.5)
            elapsed = round((time.monotonic()-t)*1000)
            valid = [f'1\t{{"choice":{i}}}\n'.encode() for i in range(3)]
            check(answer in valid, "Short inference failed")
            # Cancel while a job is queued. The first line is interrupted, the
            # second is its cancellation fence. Reuse the same worker afterwards.
            send(child, b"2\t"+REQUEST+b"cancel\n")
            check(receive(child, 3.5) == b"2\tinference\n", "Job was not interrupted")
            check(receive(child, .75) == b"cancelled\n", "Cancellation fence failed")
            send(child, b"3\t2\t1\tChoose a gesture.\t"+b"evidence "*300+b"\n")
            check(receive(child, 3.5) == b"3\ttimeout\n", "Missing deadline rejection")
            send(child, b"4\t"+REQUEST)
            check(receive(child, 3.5) == b"4"+answer[1:], "Recovery failed")
            send(child, b"stop\n")
            check(child.wait(timeout=2) == 0 and not child.stdout.read(1), "Worker did not stop cleanly")
            return dict(ready=True, readyMs=ready, choice=valid.index(answer), responseMs=elapsed,
                        interrupted=True, deadline=True, recovered=True, exited=True)
        finally:
            if child.poll() is None:
                child.kill()


def one_shot(root, wire, code, expected):
    with launch(root, root) as child:
        try:
            stdout, _ = child.communicate(wire, timeout=20)
            check(child.returncode == code and stdout == expected, f"Unexpected worker reply {stdout!r}")
        finally:
            if child.poll() is None:
                child.kill()


def watchdog(root):
    with subprocess.Popen([sys.executable, "-I", "-c", "import sys; sys.stdin.buffer.read(1)"],
                          cwd=root, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as owner:
        try:
            with launch(root, root, owner.pid) as child:
                try:
                    check(receive(child, 15) == b"ready\n", "Watchdog startup")
                    send(child, b"1\t"+REQUEST)
                    owner.communicate(b"x", timeout=3)
                    check(child.wait(timeout=2) == 3, "Worker survived owner")
                finally:
                    if child.poll() is None:
                        child.kill()
        finally:
            if owner.poll() is None:
                owner.kill()


def reject_modified(root, name, reference):
    # Operate on one private copy only. Preserve both the name and length of
    # the damaged file to distinguish digest checks from size checks.
    changed = root/"assets"/name
    check(changed.stat().st_nlink == 1 and not changed.samefile(reference), "Not a private copy")
    with changed.open("r+b") as out:
        out.seek(-1, os.SEEK_END)
        original = out.read(1)
        out.seek(-1, os.SEEK_END)
        out.write(bytes([original[0] ^ 1]))
    one_shot(root, b"", 1, b"fail\tassets\n")
    with changed.open("r+b") as out:
        out.seek(-1, os.SEEK_END)
        out.write(original)
    check(build.digest(changed) == build.digest(reference), "Test copy was not restored")


def reject_asset_link(story):
    # Both ends are disposable copies. Creating links may be unavailable to
    # standard users. Report that case explicitly and never request elevation.
    root = story.parent/"Linked"
    root.mkdir()
    shutil.copyfile(story/build.WORKER, root/build.WORKER)
    try:
        os.symlink(story/"assets", root/"assets", target_is_directory=True)
    except OSError as exc:
        if exc.winerror in (1, 50, 1314):
            return {"tested": False, "winerror": exc.winerror}
        raise
    one_shot(root, b"", 1, b"fail\tassets\n")
    return {"tested": True, "rejected": True}


def adapter_copy(root, release, story, pins):
    # Exercise the adaptive loader without introducing any new weights. This
    # is a native loader fixture, not a claim about arbitrary custom models.
    assets = root/"assets"
    assets.mkdir(parents=True)
    shutil.copyfile(release/build.ADAPTER, root/build.WORKER)
    for name in pins:
        shutil.copyfile(story/"assets"/name, assets/("story.gguf" if name == build.MODEL else name))
    size = (assets/"story.gguf").stat().st_size
    build.write(root/"StoryModel.sha256", f"GCS1 {size:010d} {pins[build.MODEL]}\n".encode())


def verify(base, release, output):
    check(os.name == "nt", "Windows x64 required")
    base, release = base.resolve(strict=True), release.resolve(strict=True)
    story, pins = inventory(base, release)
    output = build.destination(output, base, story, build.source.BASE)
    output.parent.mkdir(parents=True, exist_ok=True)
    results = {}
    with build.scratch(output.parent) as tmp:
        # Compare like-for-like calls to the original executable. A machine
        # with a different code page may also accept the old Unicode path.
        with build.scratch(tmp) as test:
            old = test/"ASCII"
            shutil.copytree(base, old)
            ascii_base = str(old).isascii()
            key = "originalASCII" if ascii_base else "originalUnicodeParent"
            results[key] = probe(old, old, old=not ascii_base)
            alt = test/"原始 路径"
            alt.mkdir()
            key = "oldChineseCwdOnly" if ascii_base else "oldUnicodeParentAndCwd"
            results[key] = probe(old, alt, old=not ascii_base)
            relocated = alt/"旧程序"
            check(old.resolve().parent == test and relocated.parent.resolve().parent == test, "Test relocation")
            old.rename(relocated)
            results["oldChineseInstall"] = probe(relocated, test, old=True)
        for tag, name in (("ascii", "GameCueStory"), ("spaces", "Story With Spaces"),
                          ("chinese", "中文游戏"), ("unicode", "故事 角色 Ω𠀋")):
            with build.scratch(tmp) as test:
                copy = test/name
                shutil.copytree(story, copy)
                results[tag] = probe(copy, copy)
                if tag == "chinese":
                    decoys = test/"Foreign CWD"
                    decoys.mkdir()
                    for item in pins:
                        build.write(decoys/item, b"invalid local placeholder")
                    results["foreignCwd"] = probe(copy, decoys)
                    for item in ("llama.dll", "ggml-cpu-x64.dll", build.MODEL):
                        reject_modified(copy, item, story/"assets"/item)
                    reparse = reject_asset_link(copy)
                    one_shot(copy, b"999\t9\t5000\tsystem\tprompt\n", 1, b"ready\nfail\tprotocol\n")
                    watchdog(copy)
        with build.scratch(tmp) as test:
            root = test/"适配器 测试"
            adapter_copy(root, release, story, pins)
            results["adapterStockFixture"] = probe(root, root)
            reject_modified(root, "story.gguf", story/"assets"/build.MODEL)
            reject_modified(root, "ggml.dll", story/"assets/ggml.dll")
    choices = {v["choice"] for v in results.values() if v["ready"]}
    check(len(choices) == 1, "Path changed the selected gesture")
    inventory(base, release)
    report = dict(worker=WORKER, manifest=MANIFEST, adapter=ADAPTER, assets=len(pins), licenses=8,
                  ansiCodePage=ctypes.WinDLL("kernel32").GetACP(), probes=results,
                  rejected={"worker": ["llama.dll", "ggml-cpu-x64.dll", build.MODEL],
                            "adapter": ["ggml.dll", "story.gguf"]},
                  asciiBaseline=ascii_base, assetsLink=reparse, malformedRejected=True, ownerExit=True)
    build.write(output, build.json_bytes(report))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--story", type=Path, required=True, help="Original 0.9.7 GameCueStory")
    parser.add_argument("--release", type=Path, required=True, help="Directory written by build.py")
    parser.add_argument("--report", type=Path, required=True, help="New evidence file outside the packages")
    args = parser.parse_args()
    print(json.dumps(verify(args.story, args.release, args.report), indent=2))
