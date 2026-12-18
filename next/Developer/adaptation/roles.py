"""Apply dependency-specific checks and build ready-to-copy overlay directories."""
from __future__ import annotations
import base64
import os
from pathlib import Path
import re
import sys

from catalog import Incompatible, digest, fingerprint, inspect, regular, verify
from prepare import PINS, run_checked
from storage import cached, copy_checked, directory, key, read, under


CHECK = "check_swap.py"
READER = "CSharp/Resources/GameCueLab.bytes"
SPEECH = "Godot/addons/gamecue_reader/speech.bin"
GESTURE = "CSharp/Runtime/GestureWeights.cs"
PLAYER = "CSharp/Runtime/GesturePlayer.cs"
GODOT = "Godot/addons/gamecue_reader/gesture_weights.gd"
VOCAB = {"turns/sequences.py", "dialogue/follow.py", "dialogue/follow.cs.inc",
         "dialogue/follow.gd.inc", "dialogue/playtest/collection.json", "run.py",
         "probes/Probe.csproj", "probes/NuGet.Config", "probes/reader.cs", "probes/reader.gd"}


def store(path, data):
    directory(path.parent)
    with path.open("xb") as file:
        file.write(data)


def defaults(data):
    # Substitution is limited to the base64 alphabet. The source model never
    # supplies names, output paths, script fragments, environment or metadata.
    tag = fingerprint(data)
    b64 = base64.b64encode(data).decode("ascii")
    return {GESTURE: ('// Local GCG1 '+tag+'\nnamespace LSM.GameAI\n{\n'
                      '    internal static class GestureWeights\n    {\n'
                      '        internal const string Data = "'+b64+'";\n    }\n}\n').encode(),
            GODOT: ('extends RefCounted\n## Local GCG1 '+tag+'\nconst DATA := "'+b64+'"\n').encode()}


def dependencies(kit, role):
    regular(kit,directory=True)
    manifest = {}
    for line in (kit/"SHA256SUMS.txt").read_text(encoding="utf8").splitlines():
        checksum,name = line.split("  ",1)
        verify(name not in manifest and re.fullmatch("[0-9a-f]{64}", checksum), "bad_kit_manifest")
        manifest[name] = checksum
    if role=="reader":
        names = {CHECK, *VOCAB}
        names.update(n for n in manifest if re.fullmatch(r"CSharp/Runtime/[A-Za-z0-9_.-]+\.cs",n))
        verify("CSharp/Runtime/SpeechHead.cs" in names, "missing_reader")
    else:
        names = {CHECK, GESTURE, PLAYER, "swap/MotionProbe.cs.txt"}
    result = {}
    for name in sorted(names):
        p = under(kit,name)
        verify(digest(p)==manifest.get(name), "changed_kit")
        result[name] = manifest[name]
    return result


def relative(state, folder, proof):
    return {"root":folder.relative_to(state).as_posix(), "seal":proof["checksum"]}


def managed(state, path, info, kit, dry):
    role = info["role"]
    profile = role=="motion"
    deps = dependencies(kit,role)
    pin = info["sha256"]
    spec = {"v":1,"id":pin,"test":key(deps),"driver":digest(Path(__file__))}
    def build(files, temp):
        job = directory(temp/"probe")
        manifest = dict(deps)
        for n,want in deps.items():
            copy_checked(kit/n, job/n, want)
        args = [sys.executable, "-X", "utf8", "-I","-B","-S", job/CHECK, role,"--out",temp/"result.json"]
        if profile:
            copy_checked(path,temp/"selected.bytes",pin)
            args.extend(["--weights",temp/"selected.bytes"])
        else:
            copy_checked(path,job/READER,pin)
            manifest[READER] = pin
        store(job/"SHA256SUMS.txt", "".join(v+"  "+n+"\n" for n,v in sorted(manifest.items())).encode())
        run_checked(args,job,role+"_check",180)
        result = read(temp/"result.json")
        verify(result.get("passed") and result.get("role")==role,"invalid_probe")
        if profile:
            verify(result["sha256"]==pin and result["samples"]>0,"wrong_gesture_probe")
            for target,blob in defaults((temp/"selected.bytes").read_bytes()).items():
                store(files/target,blob)
            report = {k:result[k] for k in ("samples","changedSamples","sameAsEmbedded")}
        else:
            checks = result["checks"]
            verify(result["episodes"]==checks["exact"] and not checks["misses"] and not checks["faults"]
                   and not checks["unintended"] and not checks["wrongPreview"], "reader_regression")
            for n in (READER,SPEECH):
                copy_checked(job/READER,files/n,pin)
            report = {"episodes":result["episodes"],"trace":checks["semanticTrace"]}
        return {"scope":"development_check", "qualityScored":False, **report}
    folder,proof,hit = cached(state,role,spec,build,dry)
    detail = {"decision":"reuse" if hit else "check_and_export" if dry else "checked",
              "trainingRequired":False,"checkRan":not hit and not dry}
    if not proof:
        return None,detail
    entry = {**relative(state,folder,proof),"source":pin,"checks":proof["result"]}
    return entry,{**detail,**entry}


def story(state, path, info, dirs, adapter, dry):
    import autostory
    pin = info["sha256"]
    spec = {"v":1,"model":pin,"worker":key(PINS["story"]),"adapter":digest(Path(autostory.__file__))}
    def build(files, temp):
        verify(dirs["story"].is_dir(),"needs_story_runtime")
        return autostory.prepare_story(path, dirs["story"], files/"GameCueStory",
                                       expected_sha256=pin,adapter_path=adapter)
    try:
        folder,proof,hit = cached(state,"story",spec,build,dry)
        if not proof:
            header = autostory.inspect_story(path)
            verify(header["action"]!="adapter_required",header["reason"])
            return None,{"decision":"prepare_"+header["action"],"trainingRequired":False,
                         "checkRan":False, "qualityScored":False}
        data = proof["result"]
        verify(data["ready"] and data["modelSha256"]==pin,"story_not_ready")
        # Also bind the deployment to the immutable worker implementation.
        autostory.verify_story(folder/"GameCueStory", expected_manifest_sha256=data["manifestSha256"])
    except autostory.StoryError as error:
        raise Incompatible(str(error)) from None
    entry = {**relative(state,folder,proof), "source":pin,"manifest":data["manifestSha256"],
             "worker":data["workerSha256"]}
    return entry,{**entry, "decision":"reuse" if hit else data["action"]+"_worker", "checkRan":not hit,
                  "trainingRequired":False, "qualityScored":False, "probe":data["probe"]}


def features(state, models, dirs, recipe, profiles, threads, dry):
    import encoder
    options = {}
    for source_id,path,info in models:
        if source_id in profiles:
            options[info["sha256"]] = profiles[source_id]
    if dry:
        # A no-write estimate must never claim to have run or validated a training task.
        return None,[{"decision":"evaluate_dependencies","source":info["sha256"],
                      "trainingRequired":None,"checkRan":False} for _,path,info in models]
    location = directory(under(state,"features"))
    engine = dirs["engine"]/next(iter(PINS["engine"]))
    runtime = dirs["native"]
    if not (engine.exists() and runtime.exists()):
        engine = runtime = None
    results = encoder.run([p for _,p,_ in models], location, recipe, engine=engine, runtime=runtime,
                          profiles=options, threads=threads)["models"]
    actions = []
    entries = []
    for (_,path,info),result in zip(models,results,strict=True):
        verify(result["status"] in ("built","reused"), "encoder_"+result.get("error","failed"))
        pin = info["sha256"]
        verify(result["source"]==pin, "encoder_input_changed")
        src = under(location,result["artifact"])
        seal = result["seal"]
        prefixed = bool(result["prefix"])
        spec = {"v":1,"encoder":pin,"artifact":seal,"target":"custom" if prefixed else "gamecue",
                "driver":digest(Path(__file__)),"exporter":digest(Path(encoder.__file__))}
        def create(files, tmp):
            if prefixed:
                # A runtime unable to insert the prefix must never silently load this head.
                copy_checked(path,files/"encoder.gguf",pin)
            else:
                for name,data in encoder.godot_files(src,seal).items():
                    store(under(files,name),data)
                copy_checked(path,files/"gamecue/intent.gguf",pin)
            return {"profile":seal}
        folder,proof,hit=cached(state,"indexes",spec,create)
        entry = {**relative(state,folder,proof),"artifact":src.relative_to(state).as_posix(),
                 "artifactSeal":seal, "source":pin, "target":"python" if prefixed else "godot"}
        activity = {k:result[k] for k in ("trained","calibrated","reused","encoded","vectorHits",
                                         "dimension","pooling","validation")}
        actions.append({**entry,**activity,"decision":result["status"],"exportReused":hit,
                        "trainingRequired":bool(result["trained"]), "checkRan":True, "nativeEncoded":result["encoded"]>0})
        entries.append(entry)
    return entries, actions
