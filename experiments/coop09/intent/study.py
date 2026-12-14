"""Compare the public reader, indexed reader, H pair and new intent checks on identical observations."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import platform
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from materialize import capture, check, digest, encode, fingerprints, read, variant

LOCK = HERE / "holdout" / "lock.json"


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", type=Path)
    p.add_argument("--editor", type=Path)
    p.add_argument("--binary", type=Path, default=capture.ART/"speech.bin")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--data", choices=("ag","h","i","controls"), required=True)
    p.add_argument("--holdout", type=Path, help="I folder containing only worlds.json and masked.json is sufficient")
    p.add_argument("--only-new", action="store_true", help="Development tests only")
    return p.parse_args()


def dataset(opts):
    if opts.data == "controls":
        sys.path.insert(0,str(capture.HERE/"checks"))
        from interruptions import dataset as controls
        data,_ = controls()
        return data,len(data["turns"])
    source = None
    if opts.data == "h":
        source = capture.HERE / "holdout/coop09-blind"
    elif opts.data == "i":
        source = opts.holdout or LOCK.parent / "questions"
        check(not opts.only_new, "all arms are mandatory")
        for file in ("worlds.json", "masked.json"):
            check(digest(source/file) == read(LOCK)["data"][file], "unexpected input")
    worlds, turns = capture.corpus(source)
    if source:
        check(len(worlds)==4 and len(turns)==256 and all(len(w["items"])==6 for w in worlds), "input shape")
    return capture.payload(worlds,turns,True),len(turns)


def main():
    args = arguments()
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    frozen = fingerprints()
    revision = sha256(encode(frozen)).hexdigest()
    head = digest(args.binary)
    check(head == read(capture.LOCK)["modelDigest"], "model changed")
    if args.data == "i":
        lock = read(LOCK)
        check(revision == lock["sourceDigest"] and head == lock["modelDigest"], "policy changed")
    else:
        check(args.holdout is None, "use --holdout only with --data i")
    data, count = dataset(args)
    inputs = encode(data)
    out = args.out
    out.mkdir(parents=True,exist_ok=False)
    capture.ART.mkdir(parents=True,exist_ok=True)
    manifest = {
        "started":datetime.now(timezone.utc).isoformat(), "platform":platform.system()+" "+platform.release()+" "+platform.machine(),
        "python":platform.python_version(), "runtime":capture.run(["dotnet","--version"]).strip(),
        "source":args.data, "sourceDigest":revision, "inputDigest":sha256(inputs).hexdigest(), "modelDigest":head,
        "primary":count, "total":len(data["turns"]), "runs":{},
    }
    if args.engine:
        manifest["godot"] = capture.run([args.engine.resolve(),"--version"]).strip()
    if args.editor:
        _,mono = capture.unity_commands(args.editor)
        manifest["mono"] = capture.run([mono,"--version"]).splitlines()[0]
        manifest["monoFile"] = digest(mono)
        manifest["unityCompiler"] = digest(args.editor.resolve().parent/"Data/DotNetSdkRoslyn/csc.dll")
    with TemporaryDirectory(dir=capture.ART) as work:
        scratch = Path(work)
        def prepare(directory, arms):
            directory.mkdir()
            return capture.prepare(directory,args.engine,args.editor,args.binary,inputs,hosts,arms)
        jobs = {} if args.only_new else prepare(scratch/"previous", ["default","indexed","pair"])
        with variant(scratch/"generated"):
            current = prepare(scratch/"current", ["pair"])
        jobs.update({(host,"intent"):details for (host,_),details in current.items()})
        for (host,mode),(directory,cmd,driver) in jobs.items():
            name = f"{host}-{mode}.csv"
            info = capture.record(directory,cmd,out/name,host,data["turns"])
            manifest["runs"][name] = {**info, "driver":driver}
            print(name,info["rows"],info["sha256"],flush=True)
    check(fingerprints()==frozen and digest(args.binary)==head, "changes during capture")
    manifest["sealed"] = datetime.now(timezone.utc).isoformat()
    capture.write(out/"capture.json",manifest)
    print("SEALED", digest(out/"capture.json"))


if __name__ == "__main__":
    main()
