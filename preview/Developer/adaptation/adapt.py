"""GameCue AI. Drop local models in Models, then run without arguments. No network."""
from __future__ import annotations
from argparse import ArgumentParser
from contextlib import nullcontext
import json
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
sys.path[:0] = [str(HERE), str(HOME/"autofit"), str(HOME/"autostory")]
import catalog
from catalog import Incompatible, digest, inspect, regular, verify
from storage import active, activate, collect, exclusive, key, read, under, write
import roles
import prepare
import ready

FAMILIES = {"reader":"reader", "motion":"motion", "encoder":"indexes", "story":"story"}
FORMAT = "gamecue.adapt.1"


def local(path):
    path = Path(path)
    if os.name=="nt":
        verify(not path.drive or path.root and re.fullmatch("[a-zA-Z]:",path.drive), "local_path_required")
        verify(not any(":" in name for name in path.parts[1:]), "local_path_required")
    p = Path(os.path.abspath(path))
    for item in (*reversed(p.parents),p):
        if item.is_symlink() or item.exists():
            regular(item,item.is_dir())
    return p


def distinct(one, other):
    verify(not one.is_relative_to(other) and not other.is_relative_to(one), "directories_overlap")


def verify_entry(root, family, entry):
    verify(isinstance(entry,dict) and type(entry.get("root")) is str and
           re.fullmatch(family+r"/[0-9a-f]{64}/files",entry["root"]),"invalid_entry")
    files = under(root,entry["root"])
    receipt = read(files.parent/"receipt.json")
    verify(isinstance(receipt,dict) and isinstance(receipt.get("spec"),dict), "invalid_receipt")
    checksum = key([receipt["spec"],receipt["contents"],receipt["result"]])
    verify(files.parent.name==key(receipt["spec"]) and receipt["checksum"]==entry["seal"]==checksum
           and receipt["contents"]==collect(files),"changed_active_artifact")
    if family=="indexes":
        verify(digest(under(root,entry["artifact"]))==entry["artifactSeal"]==receipt["spec"]["artifact"],
               "changed_active_head")
    if family=="Ready":
        verify(receipt["spec"]["entries"]==entry["configuration"],"wrong_ready_build")
    return files


def verify_active(root, table, except_roles=()):
    for role,value in table.items():
        if role in except_roles:
            continue
        if role=="encoder":
            verify(type(value) is list and value,"missing_encoder")
        for entry in (value if role=="encoder" else [value]):
            verify_entry(root, FAMILIES[role], entry)


def load_profiles(file):
    if not file:
        return {}
    data=read(file)
    verify(type(data) is dict and all(re.fullmatch("[0-9a-f]{64}",k) and type(v) is dict
           for k,v in data.items()),"invalid_profiles")
    return data


def consider(folder, report):
    groups = {}
    known = {}
    seen = set()
    scanned = catalog.inventory(folder)
    report["inputFiles"]=len(scanned)
    issues = []
    for i,path in enumerate(scanned):
        try:
            record = inspect(path)
            pin = record["sha256"]
            known[path] = pin
            if pin in seen:
                report["duplicates"]+=1
                continue
            seen.add(pin)
            groups.setdefault(record["role"],[]).append((path,record))
            report["inputs"].append(record)
        except Incompatible as exc:
            issues.append({"position":i+1,"reason":str(exc)})
    if issues:
        report["blocked"]=issues
        raise Incompatible(issues[0]["reason"])
    for role,items in groups.items():
        verify(role=="encoder" or len(items)==1, "ambiguous_"+role)
        items.sort(key=lambda p:p[1]["sha256"])
    return groups,known


def preflight(groups):
    for path,info in groups.get("story",[]):
        verify(info["architecture"]=="qwen2","unsupported_story_architecture")
        if info["precision"]=="float":
            import autostory
            header=autostory.inspect_story(path)
            verify(header["action"]!="adapter_required",header["reason"])
            verify(header["modelSha256"]==info["sha256"],"input_changed")


def adapt(models, state, *, kit=None, tools=None, recipe=None, profiles=None,
          threads=2, precision="auto", plan=False, verify_only=False, adapter=None, cache_only=False):
    start=time.monotonic()
    report={"format":FORMAT,"status":"blocked","activeChanged":False,
            "inputs":[],"duplicates":0,"decisions":{},"fullTraining":False,
            "network":False,"qualifiedForRelease":False}
    try:
        state=local(state)
        if verify_only:
            current=active(state)
            verify(current,"no_active_build")
            verify_active(state,current)
            pointer=read(state/"active.json")
            if "ready" in pointer:
                delivery=pointer["ready"]
                verify_entry(state,"Ready",delivery)
                verify(delivery["configuration"]==key(current),"wrong_ready_build")
                report["ready"]=delivery["root"]
            report.update(status="verified",digest=key(current),verified=sorted(current))
            return report
        models=local(models)
        distinct(models,state)
        kit=local(kit or HOME/"DevKit")
        project=HOME/"Project"
        private_recipe=project/"recipe.json"
        example=HOME/"autofit/example.json"
        if not recipe and private_recipe.exists():
            recipe=private_recipe
        if not profiles and (project/"profiles.json").exists():
            profiles=project/"profiles.json"
        recipe=local(recipe or example)
        adapter=local(adapter or HOME/"autostory/StoryAdapter.exe")
        dirs=prepare.environment(local(tools or HOME/"Tools")) if not isinstance(tools,dict) else {
            k:local(tools[k]) for k in prepare.BACKENDS}
        for p in (kit,adapter,recipe,*dirs.values()):
            distinct(models,p)
            distinct(state,p)
        verify(precision in ("auto","keep","q8","q4") and type(threads)==int and 1<=threads<=8,"bad_policy")
        profiles=load_profiles(local(profiles) if profiles else None)
        groups,known=consider(models,report)
        preflight(groups)
        if "encoder" in groups:
            report["exampleRecipe"]=recipe==local(example)
        verify(set(profiles) <= {r["sha256"] for p,r in groups.get("encoder",[])},"unknown_profile")
        report["precisionPolicy"]=precision
        with (nullcontext() if plan else exclusive(state)):
            old=active(state)
            report["retained"]=sorted(set(old)-set(groups))
            if old:
                report["previous"]=key(old)
            verify_active(state,old,except_roles=groups)
            updated=dict(old)
            selected={}
            for role in ("motion","reader","story","encoder"):
                if role not in groups:
                    continue
                report["step"]=role
                found=[]
                decisions=report["decisions"][role]=[]
                for path,info in groups[role]:
                    pin=info["sha256"]
                    entry={"input":pin}
                    decisions.append(entry)
                    file,meta,conv=prepare.quantize(path,info,state,dirs,precision,threads,plan)
                    entry["conversion"]=conv
                    if file is None:
                        entry["decision"]="inspect_after_quantization"
                        continue
                    current=meta["sha256"]
                    entry["selected"]=current
                    if current in selected:
                        verify(profiles.get(pin)==profiles.get(selected[current]), "ambiguous_profile")
                        entry["decision"]="duplicate_conversion"
                        report["duplicates"]+=1
                        continue
                    selected[current]=pin
                    if role=="story":
                        value,detail=roles.story(state,file,meta,dirs,adapter,plan)
                    elif role=="encoder":
                        found.append((pin,file,meta))
                        continue
                    else:
                        value,detail=roles.managed(state,file,meta,kit,plan)
                    entry.update(detail)
                    if value:
                        updated[role]=value
                if found:
                    value,events=roles.features(state,found,dirs,recipe,profiles,threads,plan)
                    by_source={d["input"]:d for d in decisions}
                    for (pin,_,_),detail in zip(found,events,strict=True):
                        by_source[pin].update(detail)
                    if value:
                        updated[role]=value
            delivery=None
            if not plan and not cache_only:
                report["step"]="assemble"
                verify(set(groups)<=set(updated),"incomplete_build")
                delivery=ready.materialize(state,updated,dirs,kit)
            report["step"]="verify_inputs"
            verify(set(catalog.inventory(models))==set(known),"inbox_changed")
            for path,pin in known.items():
                verify(digest(path)==pin,"input_changed")
            if not plan:
                verify(set(groups)<=set(updated),"incomplete_build")
                if cache_only:
                    report["digest"]=key(updated)
                else:
                    report["digest"],report["activeChanged"]=activate(state,updated,delivery)
                if delivery:
                    report["ready"]=delivery["root"]
            report["status"]="planned" if plan else "cached" if cache_only else "ready"
            report.pop("step",None)
    except Incompatible as exc:
        report["error"]=str(exc) if re.fullmatch(r"[a-z0-9_\-]{1,100}",str(exc)) else "invalid_input"
    except (OSError,ValueError,KeyError,IndexError,TypeError,RuntimeError,ArithmeticError,AttributeError) as error:
        report["error"]="local_io" if isinstance(error,OSError) else "invalid_data_or_configuration"
    finally:
        report["elapsedMs"]=round(1000*(time.monotonic()-start),2)
    return report


def display(result, chinese):
    for role,items in result["decisions"].items():
        for item in items:
            action=item.get("decision","blocked")
            conversion=item.get("conversion",{}).get("decision","")
            who=item["input"][:12]
            print(f"  {role:9} {who}  {conversion}  {action}")
            if "trained" in item:
                print("   新编码 / 复用向量" if chinese else "   Encoded / reused vectors",
                      item["encoded"],"/",item["vectorHits"])
                for keyname,title in (("trained","拟合"),("calibrated","校准"),("reused","复用")):
                    print("   ",title if chinese else keyname, ", ".join(item[keyname]) or "—")
            if "root" in item:
                print("   ",item["root"])
    if result.get("exampleRecipe"):
        print("正在使用驿站示例。接入自己的任务请放入 Project/recipe.json。" if chinese else
              "Station example only. Add Project/recipe.json for your tasks.")
    if result.get("ready"):
        print("可复制目录" if chinese else "Overlay",result["ready"])
    retained=result.get("retained",[])
    if retained:
        print("沿用未改的部分" if chinese else "Retained",", ".join(retained))
    if result["status"]=="blocked":
        print("未切换配置" if chinese else "No change to active build", result["error"])
        for issue in result.get("blocked",[]):
            print("#",issue["position"],issue["reason"])
    elif result["status"]=="ready":
        print(("准备完成，仍需验证自己的场景。" if chinese else "Prepared. Test your own scenes before release."),
              "active.json",result["digest"][:16])
    else:
        print(result["status"]," / ".join(result.get("verified",[])))


def main(args=None):
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--models",type=Path,default=HOME/"Models")
    cli.add_argument("--state",type=Path,default=HOME/"Builds")
    cli.add_argument("--kit",type=Path,default=HOME/"DevKit")
    cli.add_argument("--tools",type=Path,default=HOME/"Tools")
    cli.add_argument("--recipe",type=Path,help="Developer-supplied Fit v1 recipe")
    cli.add_argument("--profiles",type=Path,help="Optional map from input digest to encoder settings")
    cli.add_argument("--threads",type=int,default=2)
    cli.add_argument("--precision",choices=("auto","keep","q8","q4"),default="auto")
    cli.add_argument("--cache-only",action="store_true",help="Populate verified caches only. Never switch the active build")
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--plan",action="store_true",help="Inspect, no model execution or writes")
    mode.add_argument("--verify",dest="verify_only",action="store_true",help="Recheck active build integrity")
    cli.add_argument("--json",action="store_true",help="Machine-readable report on stdout")
    cli.add_argument("--lang",choices=("zh","en"),default="zh")
    cli.add_argument("--out",type=Path,help="Optional fresh path for a private report")
    opts=vars(cli.parse_args(args))
    json_mode=opts.pop("json")
    lang=opts.pop("lang")
    path=opts.pop("out")
    if path:
        try:
            path=local(path)
            distinct(path,local(opts["models"]))
            distinct(path,local(opts["state"]))
            verify(not path.exists() and path.parent.is_dir(),"new_file_required")
        except (ValueError,OSError):
            cli.error("choose a fresh report path outside the model and state folders")
    result=adapt(**opts)
    if path:
        try:
            write(path,result)
        except OSError:
            cli.error("could not create the optional report. Run --verify to inspect active state")
    if json_mode:
        print(json.dumps(result,sort_keys=True,ensure_ascii=True))
    else:
        display(result,lang=="zh")
    return int(result["status"]=="blocked")


if __name__=="__main__":
    raise SystemExit(main())
