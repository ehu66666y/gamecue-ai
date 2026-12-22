"""Review priorities cannot read an answer key or grant an action."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROGRAM = HERE / "rank.py"
rank = runpy.run_path(str(PROGRAM))


def require(ok):
    if not ok:
        raise AssertionError("review list check")


def check():
    world = {"id":"station", "verbs":{"file":["file","归档"]}, "items":[
        {"id":"record","label":"private sample","names":["私有示例"],"verbs":["file"]}]}
    cases = [["station","en","File the private sample.",""],
             ["station","zh","私有示例。","file"],
             ["station","en","She said to file the private sample.",""]]
    public = {"protocol":"gamecue.field.v1","kit":"kit","tool":"tool","hosts":["godot","dotnet"],
              "scene":{"cases":cases,"worlds":[world]}}
    def sample(index):
        return dict(tick=index,route="preview",reason="direct",verb="file",target="record",
                    hasToken=True,canConfirm=True)
    quiet = dict(tick=3,route="none",reason="reported",verb="",target="",hasToken=False,canConfirm=False)
    result = {k:public[k] for k in ("protocol","kit","tool")}
    result["traces"] = {h:dict(host=h,warmTicks=0,rows=[sample(1),sample(2),quiet.copy()])
                        for h in public["hosts"]}
    original = copy.deepcopy((public,result))
    w=rank["read"](HERE/"weights.json",rank["WEIGHTS"])
    def call(p=public,r=result,limit=10):
        out = rank["report"](p,r,w,limit)
        require(set(out)=={"format","eligible","hostDifferences","review"})
        require(all(set(row)=={"row","hostDifference"} for row in out["review"]))
        return out
    out=call()
    require(out["eligible"]==2 and out["hostDifferences"]==0)
    require(sorted(x["row"] for x in out["review"])==[1,2])
    require(call(limit=1)["review"]==out["review"][:1] and call()==out)
    require((public,result)==original)
    split=copy.deepcopy(result)
    split["traces"]["godot"]["rows"][2]=sample(3)
    require(call(r=split,limit=1)["review"]==[{"row":3,"hostDifference":True}])
    def deny(p=public,r=result,limit=10):
        try:
            call(p,r,limit)
        except ValueError:
            return
        raise AssertionError("invalid capture passed")
    for limit in (0,-1,10000,True):
        deny(limit=limit)
    for k,v in (("tick",2), ("target","other"), ("verb","open"), ("hasToken",False),
                ("canConfirm",1), ("route","execute"),("reason","not a category")):
        broken=copy.deepcopy(result)
        broken["traces"]["godot"]["rows"][0][k]=v
        deny(r=broken)
    short=copy.deepcopy(result)
    short["traces"]["godot"]["rows"].pop()
    deny(r=short)
    broken=copy.deepcopy(public)
    broken["scene"]["worlds"][0]["items"][0]["verbs"]=[]
    deny(p=broken)
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        def save(name,value):
            data=json.dumps(value,ensure_ascii=False,sort_keys=True).encode("utf8")
            (root/name).write_bytes(data)
            return sha256(data).hexdigest()
        result["public"]=save("in.json",public)
        seal=save("run.json",result)
        def invoke(code):
            return subprocess.run([sys.executable,"-I","-B","-S","-X","utf8",str(PROGRAM),
                "--public","in.json","--results","run.json","--seal",code], cwd=root,
                timeout=15,encoding="utf8",capture_output=True)
        trial=invoke(seal)
        require(trial.returncode==0 and json.loads(trial.stdout)==out and not trial.stderr)
        require(invoke("0"*64).returncode!=0)
        save("in.json",broken)
        failed=invoke(seal)
        require(failed.returncode!=0 and not failed.stdout and "private sample" not in failed.stderr)
        require(len(list(root.iterdir()))==2)
    print("Passed stable order, differences, invalid previews, seals and output minimization")


if __name__=="__main__":
    check()
