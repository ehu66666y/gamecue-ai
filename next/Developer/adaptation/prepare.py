"""Known, signed-by-digest tools operate on staged model data only."""
from __future__ import annotations
import json
import os
from pathlib import Path
import re
import subprocess

from catalog import Incompatible, digest, inspect, regular, verify
from storage import cached, copy_checked, directory, key, read, under

HERE = Path(__file__).resolve().parent
TOOLSET = "ead929e01823b81563a8b855f12746f867cd50de17d51830df6cb10214db86f1"
verify(digest(HERE/"tools.json") == TOOLSET, "invalid_tool_inventory")
PINS = read(HERE/"tools.json")
BACKENDS = ("engine", "native", "quant", "story", "addon")


def source_paths(repo):
    local = repo/".artifacts"
    return {"engine":local/"godot-4.8", "native":local/"edge10-fit/v3-clean/package/addons/gamecue_ai/native",
            "addon":repo/"godot/addons/gamecue_ai", "quant":local/"fit040/quant", "story":local/"stage10/GameCueStory"}


def contents(dirs, group):
    for name,expected in PINS[group].items():
        file = under(dirs[group], name)
        verify(file.exists(), "needs_"+group+"_runtime")
        verify(digest(file)==expected, "changed_"+group+"_runtime")
        yield name,file,expected


def run_checked(args, cwd, step, timeout=200):
    # Never add the model directory to the executable or DLL search path.
    safe = {"SYSTEMROOT","WINDIR","USERPROFILE","LOCALAPPDATA","APPDATA","TEMP","TMP",
            "PROCESSOR_ARCHITECTURE","NUMBER_OF_PROCESSORS","OS","PROGRAMFILES","PROGRAMDATA",
            "PROGRAMFILES(X86)","PROGRAMW6432","HOMEDRIVE","HOMEPATH","COMSPEC","SYSTEMDRIVE",
            "HOME","LANG","LC_ALL","TMPDIR"}
    env = {k:v for k,v in os.environ.items() if k.upper() in safe}
    if os.name=="nt":
        system = Path(env["SYSTEMROOT"])/"System32"
        installed = Path(env["PROGRAMFILES"])/"dotnet"
        if step in ("reader_check","motion_check"):
            verify((installed/"dotnet.exe").is_file(),"needs_dotnet_sdk")
        env.update(PATH=os.pathsep.join(map(str,(system,installed))), PATHEXT=".EXE",
                   NoDefaultCurrentDirectoryInExePath="1")
    else:
        env["PATH"]="/usr/bin:/bin:/usr/local/bin"
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", PYTHONDONTWRITEBYTECODE="1")
    try:
        proc = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, timeout=timeout,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except (OSError,subprocess.SubprocessError):
        raise Incompatible(step+"_not_available") from None
    verify(proc.returncode==0, step+"_failed")
    return proc.stdout


def stage_tools(dirs, stage, group):
    target = directory(stage/group)
    for name,file,expected in contents(dirs,group):
        copy_checked(file,target/name,expected)
    return target


def environment(tools):
    return {group:tools/group for group in BACKENDS}


def quantize(path, record, state, dirs, precision, threads, dry=False):
    if record["precision"]!="float" or precision=="keep":
        return path, record, {"decision":"reuse_source","produced":False,
                              "reason":"keep_float" if record["precision"]=="float" else "already_quantized"}
    target = {"auto":"Q8_0","q8":"Q8_0","q4":"Q4_K_M"}[precision]
    spec = {"v":1,"input":record["sha256"],"target":target,"tools":key(PINS["quant"]),"threads":threads}
    def create(folder, scratch):
        tool = stage_tools(dirs,scratch,"quant")
        source = scratch/"input.gguf"
        copy_checked(path,source,record["sha256"])
        dest = folder/"model.gguf"
        log = run_checked([tool/"llama-quantize.exe",source,dest,target,str(threads)],tool,"quantize",1800)
        produced = inspect(dest)
        verify(produced["precision"]=="prequantized" and
               all(record[k]==produced[k] for k in ("role","architecture","dimension","pooling")),
               "converted_model_mismatch")
        return {"model":produced,"mixedFallback":[s.decode("ascii") for s in
                re.findall(rb"\d+ of \d+ tensor\(s\) required fallback quantization",log)]}
    folder,proof,hit = cached(state,"conversions",spec,create,dry=dry)
    if proof is None:
        return None,None,{"decision":"quantize","produced":False,"target":target}
    file = folder/"model.gguf"
    model = proof["result"]["model"]
    verify(proof["contents"]=={"model.gguf":model["sha256"]} and model["role"]==record["role"] and
           model["precision"]=="prequantized","changed_converted_model")
    return file,model,{"decision":"reuse_conversion" if hit else "quantized", "target":target,
                       "produced":not hit,"mixedFallback":proof["result"]["mixedFallback"]}
