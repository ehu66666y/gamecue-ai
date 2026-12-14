"""Optional public vocabulary contrast. Not an evaluation of hidden-object discovery."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import platform
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import scope
from scope import capture, check, digest, earlier, encode, fingerprints, read

LOCK = HERE/"holdout/lock.json"
BASES = {"h":HERE.parent/"routing/holdout/coop09-blind", "i":HERE.parent/"intent/holdout/questions"}


def vocabulary(world):
    # Deliberately public strings. No IDs, counts per name, permissions, item groupings,
    # coordinates, appearance state or predictions. In a product use an authoring glossary.
    words = {word for item in world["items"] for word in (item["label"],*item["names"])}
    return sorted(words)


def inputs(worlds, prompts):
    plain = capture.payload(worlds,prompts,True)
    public = capture.payload([{**w,"public_nouns":vocabulary(w)} for w in worlds],prompts,True)
    check(public["turns"]==plain["turns"],"different inputs")
    for a,b in zip(plain["worlds"],public["worlds"],strict=True):
        check(a=={k:v for k,v in b.items() if k!="public_nouns"},"extra information")
    return plain,public


def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path)
    p.add_argument("--editor",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--binary",type=Path,default=capture.ART/"speech.bin")
    p.add_argument("--data",choices=["ag","h","i","j"],required=True)
    p.add_argument("--holdout",type=Path)
    p.add_argument("--only-guard",action="store_true")
    return p.parse_args()


def main():
    args=arguments()
    hosts=["dotnet"]+(["godot"] if args.engine else [])+(["unity"] if args.editor else [])
    modes=["guard","declared"] if args.only_guard else ["default","intent","guard","declared"]
    frozen=fingerprints()
    revision=sha256(encode(frozen)).hexdigest()
    head=digest(args.binary)
    check(head == read(capture.LOCK)["modelDigest"],"model changed")
    if args.data=="j":
        check(not args.only_guard,"all comparisons required")
        spec=read(LOCK)
        check(revision==spec["sourceDigest"] and head==spec["modelDigest"],"policy changed")
        source=args.holdout or LOCK.parent/"questions"
        for f in ("masked.json","worlds.json"):
            check(digest(source/f)==spec["data"][f],"input differs from commitment")
    else:
        check(args.holdout is None,"holdout only applies to j")
        source=BASES.get(args.data)
    worlds,turns=capture.corpus(source)
    if source:
        check(len(turns)==256 and len(worlds)==4 and all(len(w["items"])==6 for w in worlds),"shape")
    plain,public=inputs(worlds,turns)
    normal,extended=encode(plain),encode(public)
    log={"source":args.data,"sourceDigest":revision,"modelDigest":head,
         "inputDigest":sha256(normal).hexdigest(),"publicDigest":sha256(extended).hexdigest(),
         "primary":len(turns),"total":len(plain["turns"]),"runs":{},
         "started":datetime.now(timezone.utc).isoformat(),"python":platform.python_version(),
         "platform":platform.system()+" "+platform.release()+" "+platform.machine(),
         "runtime":capture.run(["dotnet","--version"]).strip()}
    if args.engine:
        log["godot"]=capture.run([args.engine.resolve(),"--version"]).strip()
    if args.editor:
        _,mono=capture.unity_commands(args.editor)
        log["mono"]=capture.run([mono,"--version"]).splitlines()[0]
        log["monoFile"]=digest(mono)
        log["unityCompiler"]=digest(args.editor.resolve().parent/"Data/DotNetSdkRoslyn/csc.dll")
    args.out.mkdir(parents=True,exist_ok=False)
    capture.ART.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=capture.ART) as d:
        scratch=Path(d)
        jobs={}
        def stage(mode):
            out=scratch/mode
            out.mkdir()
            batch=capture.prepare(out,args.engine,args.editor,args.binary,extended if mode=="declared" else normal,
                                  hosts,["default" if mode=="default" else "pair"])
            jobs.update({(host,mode):x for (host,_),x in batch.items()})
        if "default" in modes:
            stage("default")
            with earlier.variant(scratch/"intent-source"):
                stage("intent")
        with scope.variant(scratch/"scope-source"):
            stage("guard")
            stage("declared")
        for (host,mode),(directory,cmd,driver) in jobs.items():
            name=host+"-"+mode+".csv"
            info=capture.record(directory,cmd,args.out/name,host,plain["turns"])
            log["runs"][name]={**info,"driver":driver}
            print(name,info["rows"],info["sha256"],flush=True)
    check(digest(args.binary)==head and fingerprints()==frozen,"source drift")
    log["sealed"]=datetime.now(timezone.utc).isoformat()
    capture.write(args.out/"capture.json",log)
    print("SEALED",digest(args.out/"capture.json"))


if __name__=="__main__":
    main()
