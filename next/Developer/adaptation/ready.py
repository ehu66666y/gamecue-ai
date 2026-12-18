"""Materialize copyable local outputs without touching an installed game."""
from pathlib import Path

from catalog import digest, verify
import prepare
from storage import cached, copy_checked, key, read, under, write


# A copied standalone encoder uses the verified stock addon. A merged
# Preview 5 SDK must retain its stricter Unicode validation and typed paths.
RULES = "Godot/addons/gamecue_ai/rules.gd"
RULES_HASH = "fc46d771dcc3a7b3124a0e978734686b7539039b8008c0d161f8b46297a6d65e"


def materialize(root, entries, tools, kit):
    """One encoder goes straight to the overlay. Many stay independent choices."""
    encoders = entries.get("encoder", [])
    native = any(item["target"]=="godot" for item in encoders)
    support = {k:key(prepare.PINS[k]) for k in ("native","addon")} if native else {}
    compatible = native and (kit/RULES).is_file() and digest(under(kit,RULES))==RULES_HASH
    if compatible:
        support["sdkRules"]=RULES_HASH
    spec = {"v":1,"entries":key(entries),"builder":digest(Path(__file__)),"support":support}

    notices = ("Licenses/llama.cpp-LICENSE.txt","Licenses/ggml-LICENSE.txt")
    if native:
        support["notices"]=key([prepare.PINS["story"][n] for n in notices])

    def assemble(dest, scratch):
        def copy(entry, base):
            folder = under(root,entry["root"])
            receipt = read(folder.parent/"receipt.json")
            verify(receipt["checksum"]==entry["seal"]==key([receipt["spec"],receipt["contents"],receipt["result"]]),
                   "changed_active_artifact")
            for name,pin in sorted(receipt["contents"].items()):
                copy_checked(under(folder,name),under(base,name),pin)
        plan = {"format":"gamecue.overlay.1","configuration":key(entries),
                "roles":sorted(entries),"encoders":[],"launchAutomatically":False}
        for label in ("reader","motion","story"):
            if label in entries:
                copy(entries[label],dest)
        if "story" in entries:
            plan["storyManifestSha256"]=entries["story"]["manifest"]
        for item in encoders:
            variant = "Candidates/"+item["source"]+"/" if len(encoders)>1 else ""
            is_native = item["target"]=="godot"
            location = variant+("Godot" if is_native else "Python")
            base = under(dest,location)
            copy(item,base)
            if is_native:
                addon = base/"addons/gamecue_ai"
                for group,folder in [("native",addon/"native"),("addon",addon)]:
                    for name,path,checksum in prepare.contents(tools,group):
                        if group=="addon" and name=="specialists.gd" and (folder/name).is_file():
                            # godot_files emitted the direct-head dispatcher. contents()
                            # above has still checked the original toolkit's copy.
                            import encoder
                            verify(digest(under(folder,name)) == encoder.SPECIALISTS_SHA, "changed_binary_dispatcher")
                            continue
                        if compatible and group=="addon" and name=="rules.gd":
                            copy_checked(under(kit,RULES),under(folder,name),RULES_HASH)
                        else:
                            copy_checked(path,under(folder,name),checksum)
                for n in notices:
                    copy_checked(under(tools["story"],n),addon/n,prepare.PINS["story"][n])
            meta = under(root,item["artifact"])
            component = under(dest,variant+"Encoder")
            copy_checked(meta,component/"head.json",item["artifactSeal"])
            plan["encoders"].append({"destination":location,"model":item["source"],
                                     "head":variant+"Encoder/head.json","sha256":item["artifactSeal"],
                                     "prefixAwareHostRequired":not is_native})
        write(dest/"overlay.json",plan)
        return {"configuration":plan["configuration"],"candidateCount":len(encoders)}

    folder,receipt,_=cached(root,"Ready",spec,assemble)
    return {"root":folder.relative_to(root).as_posix(),"seal":receipt["checksum"],
            "configuration":receipt["result"]["configuration"]}
