"""GameCue AI. Drop local models in Models, then run without arguments. No network."""
from __future__ import annotations
from argparse import ArgumentParser
import base64
from contextlib import nullcontext
import json
import os
from pathlib import Path
import re
import sys
import tempfile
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
RECOVERY = {
    "recipe_requires_encoder": (
        "resubmit_encoders",
        "指定 --recipe 时，请放回要保留的全部编码器，运行普通构建或 --plan。仅更换其他模型、复检或校验时请去掉 --recipe。",
        "Put all encoders to keep back in Models and run a normal build or --plan. "
        "Omit --recipe for a partial swap without encoders, --verify or --refresh."),
    "missing_recipe": ("restore_recipe", "请检查 --recipe 指向的本地 JSON 文件。",
                       "Check the local JSON file selected with --recipe."),
    "stale_reader_check": ("recheck_cached_reader", "口令检查已过期。请用 --refresh 复检缓存的口令头。",
                           "Run --refresh with the current SDK to recheck the cached reader."),
    "stale_motion_check": ("recheck_cached_motion", "动作检查已过期。请用 --refresh 复检缓存的动作参数。",
                           "Run --refresh with the current SDK to recheck the cached motion profile."),
    "reader_kit_unavailable": ("restore_reader_kit", "请用 --kit 指定完整可信的 DevKit，恢复口令检查所需文件。",
                               "Use --kit with an intact trusted DevKit for the reader check."),
    "motion_kit_unavailable": ("restore_motion_kit", "请用 --kit 指定完整可信的 DevKit，恢复动作检查所需文件。",
                               "Use --kit with an intact trusted DevKit for the motion check."),
    "needs_dotnet_sdk": ("restore_dotnet_sdk", "请检查本机 .NET 10 SDK，再运行本次检查。",
                         "Check the local .NET 10 SDK before retrying this check."),
    "reader_regression": ("replace_reader", "口令头未通过当前开发集。请换用兼容的口令头再试。",
                          "The reader failed the current development replay. Submit a compatible reader."),
    "stale_encoder_protocol": ("resubmit_encoders", "请按原配方和选项重新提交全部编码器，生成当前版本可用的分类器。",
                               "Resubmit the full encoder set with the original recipe and options to refresh the heads."),
    "stale_encoder_runtime": ("refresh_encoder_overlay", "请用当前完整开发包运行 --refresh 更新编码器的 Godot 运行库。",
                              "Run --refresh with the current full SDK to update the Godot encoder overlay."),
    "stale_story_runtime": ("resubmit_story", "请用当前完整开发包重新提交剧情模型，复检工作进程。",
                            "Resubmit the story model with the current full SDK to check its worker."),
}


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


def verify_entry(root, family, entry, *, kit=None):
    verify(isinstance(entry,dict) and type(entry.get("root")) is str and
           re.fullmatch(family+r"/[0-9a-f]{64}/files",entry["root"]),"invalid_entry")
    files = under(root,entry["root"])
    receipt = read(files.parent/"receipt.json")
    verify(isinstance(receipt,dict) and isinstance(receipt.get("spec"),dict), "invalid_receipt")
    checksum = key([receipt["spec"],receipt["contents"],receipt["result"]])
    verify(files.parent.name==key(receipt["spec"]) and receipt["checksum"]==entry["seal"]==checksum
           and receipt["contents"]==collect(files),"changed_active_artifact")
    if family in ("reader","motion"):
        verify(entry["source"]==receipt["spec"]["id"] and entry["checks"]==receipt["result"],
               "changed_active_artifact")
    if family=="story":
        import autostory
        spec, result = receipt["spec"], receipt["result"]
        verify(result["ready"] and entry["source"]==result["modelSha256"]==spec["model"]
               and entry["manifest"]==result["manifestSha256"] and entry["worker"]==result["workerSha256"],
               "changed_active_artifact")
        # An importer update alone does not invalidate a worker. Recheck the retained
        # installation under the new pins without launching it or reading the inbox.
        if spec["worker"]!=key(prepare.PINS["story"]) or spec["adapter"]!=digest(Path(autostory.__file__)):
            try:
                checked=autostory.verify_story(files/"GameCueStory", expected_manifest_sha256=entry["manifest"])
            except (ValueError,OSError):
                raise Incompatible("stale_story_runtime") from None
            verify(checked["verified"] and checked["modelSha256"]==entry["source"] and
                   checked["workerSha256"]==entry["worker"], "stale_story_runtime")
    if family=="indexes":
        import encoder
        artifact=under(root,entry["artifact"])
        verify(entry["artifactSeal"]==receipt["spec"]["artifact"],"changed_active_head")
        # Use the very same digest, protocol and backend checks as predict and export.
        try:
            head=encoder._open(artifact,entry["artifactSeal"])
        except ValueError as exc:
            if str(exc)=="artifact-protocol":
                raise Incompatible("stale_encoder_protocol") from None
            raise Incompatible("changed_active_head") from None
        verify(head["encoder"]["sha256"]==entry["source"]==receipt["spec"]["encoder"],"changed_active_head")
        prefixed=bool(head["encoder"]["prefix"])
        dispatch = receipt["contents"].get(encoder.SPECIALISTS)
        if encoder._binary(head["profile"]) and not prefixed:
            verify(dispatch == encoder.SPECIALISTS_SHA, "stale_encoder_protocol")
        else:
            verify(dispatch is None, "changed_active_head")
        model="encoder.gguf" if prefixed else "gamecue/intent.gguf"
        verify(entry["target"]==("python" if prefixed else "godot")
               and receipt["contents"].get(model)==entry["source"],"changed_active_head")
    if family=="Ready":
        verify(receipt["spec"]["entries"]==entry["configuration"],"wrong_ready_build")
        support=receipt["spec"]["support"]
        if support:
            rules=kit/ready.RULES
            strict=rules.is_file() and digest(under(kit,ready.RULES))==ready.RULES_HASH
            verify(all(support.get(group)==key(prepare.PINS[group]) for group in ("native","addon"))
                   and support.get("sdkRules")== (ready.RULES_HASH if strict else None), "stale_encoder_runtime")
    return files


def verify_active(root, table, kit, report, except_roles=(), *, verify_only=False):
    refresh={}
    for role,value in table.items():
        if role in except_roles:
            continue
        report["step"]=role
        if role=="encoder":
            verify(type(value) is list and value,"missing_encoder")
        for entry in (value if role=="encoder" else [value]):
            files=verify_entry(root, FAMILIES[role], entry)
            if role not in ("reader","motion"):
                continue
            # Use the producer's actual key, including the driver and only this
            # probe's dependencies. Dry lookup never starts a child or writes.
            info={"role":role,"sha256":entry["source"]}
            try:
                current,_=roles.managed(root,None,info,kit,True)
            except Incompatible as exc:
                if str(exc) not in ("bad_kit_manifest","changed_kit","missing_reader"):
                    raise
                raise Incompatible(role+"_kit_unavailable") from None
            except (ValueError,OSError):
                raise Incompatible(role+"_kit_unavailable") from None
            if current!=entry:
                verify(not verify_only, "stale_"+role+"_check")
                refresh[role]=(files,info)
    report.pop("step",None)
    return refresh


def recheck(root, files, info, kit, dry):
    """Recover only sealed binary data. Never import or execute a generated script."""
    if info["role"]=="reader":
        source=under(files,roles.READER)
        model=inspect(source)
        verify(model["role"]=="reader" and model["sha256"]==info["sha256"], "changed_active_artifact")
        return roles.managed(root,source,info,kit,dry)
    source=under(files,roles.GODOT)
    verify(regular(source)<=4096, "changed_active_artifact")
    match=re.search(rb'(?m)^const DATA := "([A-Za-z0-9+/]{188})"$',source.read_bytes())
    verify(match, "changed_active_artifact")
    data=base64.b64decode(match[1],validate=True)
    verify(catalog.fingerprint(data)==info["sha256"] and catalog.small(data)["role"]=="motion",
           "changed_active_artifact")
    if dry:
        return roles.managed(root,None,info,kit,True)
    with tempfile.TemporaryDirectory(dir=root,prefix=".recheck-") as tmp:
        path=Path(tmp)/"motion.bytes"
        roles.store(path,data)
        return roles.managed(root,path,info,kit,False)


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
    if "encoder" in groups:
        import encoder
        for _,info in groups["encoder"]:
            verify(info["dimension"] <= encoder.host.WIDTH_LIMIT, "encoder_unsupported-dimension")
    for path,info in groups.get("story",[]):
        verify(info["architecture"]=="qwen2","unsupported_story_architecture")
        if info["precision"]=="float":
            import autostory
            header=autostory.inspect_story(path)
            verify(header["action"]!="adapter_required",header["reason"])
            verify(header["modelSha256"]==info["sha256"],"input_changed")


def adapt(models, state, *, kit=None, tools=None, recipe=None, profiles=None,
          threads=2, precision="auto", plan=False, verify_only=False, adapter=None, cache_only=False,
          refresh_only=False):
    start=time.monotonic()
    report={"format":FORMAT,"status":"blocked","activeChanged":False,
            "inputs":[],"duplicates":0,"decisions":{},"fullTraining":False,
            "network":False,"qualifiedForRelease":False}
    try:
        state=local(state)
        kit=local(kit or HOME/"DevKit")
        distinct(state,kit)
        verify(sum((plan,verify_only,refresh_only))<=1,"bad_policy")
        explicit_recipe = recipe is not None
        verify(not (explicit_recipe and (verify_only or refresh_only)), "recipe_requires_encoder")
        if verify_only:
            current=active(state)
            verify(current,"no_active_build")
            verify_active(state,current,kit,report,verify_only=True)
            pointer=read(state/"active.json")
            verify("ready" in pointer,"missing_ready_build")
            delivery=pointer["ready"]
            verify_entry(state,"Ready",delivery,kit=kit)
            verify(delivery["configuration"]==key(current),"wrong_ready_build")
            report["ready"]=delivery["root"]
            if "encoder" in current:
                report["retainedRecipeNotChecked"] = True
            report.update(status="verified",digest=key(current),verified=sorted(current))
            return report
        models=local(models)
        distinct(models,state)
        project=HOME/"Project"
        adapter=local(adapter or HOME/"autostory/StoryAdapter.exe")
        dirs=prepare.environment(local(tools or HOME/"Tools")) if not isinstance(tools,dict) else {
            k:local(tools[k]) for k in prepare.BACKENDS}
        for p in (kit,adapter,*dirs.values()):
            distinct(models,p)
            distinct(state,p)
        verify(precision in ("auto","keep","q8","q4") and type(threads)==int and 1<=threads<=8,"bad_policy")
        if refresh_only:
            verify(profiles is None,"bad_policy")
            verify(state.is_dir(),"no_active_build")
            groups,known={},{}
            report.update(inputFiles=0,refreshOnly=True)
        else:
            if explicit_recipe and not models.exists():
                raise Incompatible("recipe_requires_encoder")
            try:
                groups,known=consider(models,report)
            except Incompatible as exc:
                if explicit_recipe and str(exc)=="empty_inbox":
                    raise Incompatible("recipe_requires_encoder") from None
                raise
        verify(not explicit_recipe or "encoder" in groups, "recipe_requires_encoder")
        preflight(groups)
        if "encoder" in groups:
            private_recipe=project/"recipe.json"
            example=HOME/"autofit/example.json"
            recipe=local(recipe if explicit_recipe else private_recipe if private_recipe.exists() else example)
            distinct(models,recipe)
            distinct(state,recipe)
            verify(recipe.is_file(), "missing_recipe")
            report["exampleRecipe"]=recipe==local(example)
        # The project can retain settings for other models. An explicit file is
        # a per-invocation request and must match the submitted encoders.
        sources={r["sha256"] for _,r in groups.get("encoder",[])}
        if profiles is not None:
            profile_source="explicit"
            profiles=load_profiles(local(profiles))
            verify(set(profiles) <= sources,"unknown_profile")
        else:
            profile_source="project"
            file=project/"profiles.json"
            profiles=load_profiles(local(file)) if sources and file.exists() else {}
            if profiles:
                report["unusedProfiles"]=len(profiles.keys()-sources)
                profiles={pin:options for pin,options in profiles.items() if pin in sources}
        report["precisionPolicy"]=precision
        with (nullcontext() if plan else exclusive(state)):
            old=active(state)
            verify(not refresh_only or old,"no_active_build")
            if old:
                report["previous"]=key(old)
            refresh=verify_active(state,old,kit,report,except_roles=groups)
            report["retained"]=sorted(set(old)-set(groups)-set(refresh))
            if "encoder" in report["retained"]:
                report["retainedRecipeNotChecked"] = True
            updated=dict(old)
            selected={}
            for role,(files,info) in refresh.items():
                report["step"]=role
                item={"input":info["sha256"],"selected":info["sha256"],"retainedInput":True,
                      "conversion":{"decision":"cached_model","produced":False}}
                report["decisions"][role]=[item]
                value,detail=recheck(state,files,info,kit,plan)
                item.update(detail)
                verify(plan or value,"incomplete_build")
                if value:
                    updated[role]=value
            for role in ("motion","reader","story","encoder"):
                if role not in groups:
                    continue
                report["step"]=role
                found=[]
                decisions=report["decisions"][role]=[]
                for path,info in groups[role]:
                    pin=info["sha256"]
                    entry={"input":pin}
                    if role=="encoder":
                        entry["profile"]=profile_source if pin in profiles else "default"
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
            if not refresh_only:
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
        if report["error"] in RECOVERY:
            report["recovery"]=RECOVERY[report["error"]][0]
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
            if "profile" in item:
                print("   编码器选项" if chinese else "   Encoder options",item["profile"])
            if "trained" in item:
                print("   新编码 / 复用向量" if chinese else "   Encoded / reused vectors",
                      item["encoded"],"/",item["vectorHits"])
                for keyname,title in (("trained","拟合"),("calibrated","校准"),("reused","复用")):
                    print("   ",title if chinese else keyname, ", ".join(item[keyname]) or "—")
                scores=item["validation"]
                print("   验证错误 / 总数" if chinese else "   Validation errors / total",
                      scores["wrong"],"/",scores["n"],
                      "错误激活" if chinese else "wrong active",scores["wrongActive"])
            if "root" in item:
                print("   ",item["root"])
    if result.get("retainedRecipeNotChecked"):
        print("沿用已选编码器。未检查项目配方和例句，也未重新验证。要应用变更，请重新提交全部编码器。" if chinese else
              "Retained encoder. Project recipe and examples were not checked or rescored. "
              "Resubmit all encoders to apply changes.")
    if result.get("unusedProfiles"):
        print("本次未使用的项目配置数" if chinese else "Unused project profiles",result["unusedProfiles"])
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
        if result["error"] in RECOVERY:
            print(RECOVERY[result["error"]][1 if chinese else 2])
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
    cli.add_argument("--recipe",type=Path,help="Fit v1 recipe. Submit all encoders to keep in this build or plan.")
    cli.add_argument("--profiles",type=Path,help="Optional map from input digest to encoder settings")
    cli.add_argument("--threads",type=int,default=2)
    cli.add_argument("--precision",choices=("auto","keep","q8","q4"),default="auto")
    cli.add_argument("--cache-only",action="store_true",help="Populate verified caches only. Never switch the active build")
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--plan",action="store_true",help="Inspect, no model execution or writes")
    mode.add_argument("--verify",dest="verify_only",action="store_true",help="Check active integrity and SDK compatibility")
    mode.add_argument("--refresh",dest="refresh_only",action="store_true",
                      help="Recheck affected cached models with this SDK. Ignore the model inbox")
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
