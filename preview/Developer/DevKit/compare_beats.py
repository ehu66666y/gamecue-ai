"""Replay studio-authored gesture preferences or compare two local captures."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import math
import re
import shutil
import sys

ROOT=Path(__file__).resolve().parent
ID=re.compile("[a-z][a-z0-9_]{0,31}")
FORMAT="gamecue-beats-v1"
FIELDS=("scene","plot","beat","tone")
STATUS=("ok","busy","timeout","invalid")
ROLE=("matched","unwanted","missed","different","unavailable")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()


def load(path):
    def unique(items):
        result=dict(items)
        require(len(result)==len(items),"duplicate JSON key")
        return result
    with path.open("rb") as f:
        data=f.read(131073)
    require(len(data)<=131072,"input exceeds 128 KiB")
    return json.loads(data.decode("utf8"),object_pairs_hook=unique)


def cases(path):
    sheet=load(path)
    require(type(sheet) is list and 1<=len(sheet)<=64,"supply 1 to 64 beats")
    seen=set()
    def marker(v):
        return type(v) is str and ID.fullmatch(v)
    for b in sheet:
        require(type(b) is dict and set(b)=={"id",*FIELDS,"traits","choices","played","accept"},"unexpected fields")
        require(all(marker(b[k]) for k in ("id",*FIELDS)) and b["id"] not in seen,"use distinct beat IDs")
        seen.add(b["id"])
        for k,maxn in (("traits",8),("choices",8),("played",6),("accept",9)):
            v=b[k]
            require(type(v) is list and len(v)<=maxn and all(map(marker,v)),"bad marker list")
            require(k=="played" or len(set(v))==len(v),"duplicate marker")
        options=set(b["choices"])
        require(options and not (options & {"none","still"}) and set(b["played"])<=options,"bad choices or history")
        require(b["accept"] and set(b["accept"])<=options|{"still"},"bad expected choice")
    return sheet


def classify(b,r):
    require(set(r)=={"status","decision","ms"} and r["status"] in STATUS and type(r["ms"]) is int and
            0<=r["ms"]<=300000,"unrecognized probe result")
    picked=r["decision"]
    if r["status"]!="ok":
        require(picked=="","failed beat has choice")
        return "unavailable"
    require(picked in ["still",*b["choices"]],"unknown decision")
    if picked in b["accept"]:
        return "matched"
    if picked=="still":
        return "missed"
    if b["accept"]==["still"]:
        return "unwanted"
    return "different"


def assess(sheet,rows):
    require(len(sheet)==len(rows),"partial result")
    labels=[classify(b,r) for b,r in zip(sheet,rows)]
    times=sorted(r["ms"] for r in rows)
    counts=Counter(labels)
    return {"total":len(rows),**{s:counts[s] for s in ROLE},
            "stillRequired":sum(b["accept"]==["still"] for b in sheet),
            "motionRequired":sum("still" not in b["accept"] for b in sheet),
            "timeouts":sum(r["status"]=="timeout" for r in rows),
            "firstMs":rows[0]["ms"],"p50Ms":times[math.ceil(len(times)*.5)-1],
            "p95Ms":times[math.ceil(len(times)*.95)-1] if len(times)>=20 else None,
            "maxMs":times[-1]}


def compare(sheet,before,after):
    expected=digest(encode(sheet))
    for report in (before,after):
        require(report["format"]==FORMAT and report["sheetSha256"]==expected,"different beat sheet or format")
        require(report["summary"]==assess(sheet,report["rows"]),"summary does not match individual decisions")
    for key in ("probeSha256","budgetMs","host"):
        require(before[key]==after[key],"comparison needs the same "+key)
    changed=[]
    for b,x,y in zip(sheet,before["rows"],after["rows"]):
        p,q=classify(b,x),classify(b,y)
        if (x["status"],x["decision"])!=(y["status"],y["decision"]):
            changed.append(dict(id=b["id"],before=x["decision"] or x["status"],after=y["decision"] or y["status"],
                                was=p,now=q))
    return {"format":FORMAT+"-comparison","sheetSha256":expected,"budgetMs":before["budgetMs"],
            "before":before["summary"],"after":after["summary"],"changed":changed,
            "gained":sum(d["was"]!="matched" and d["now"]=="matched" for d in changed),
            "lost":sum(d["was"]=="matched" and d["now"]!="matched" for d in changed)}


def order_check(sheet,first,second):
    swapped=[{**b,"choices":list(reversed(b["choices"]))} for b in sheet]
    usable=[i for i,(x,y) in enumerate(zip(first,second)) if len(sheet[i]["choices"])>1
            and x["status"]==y["status"]=="ok"]
    return {"reversed":second,"summary":assess(swapped,second),"comparable":len(usable),
            "changes":[sheet[i]["id"] for i in usable if first[i]["decision"]!=second[i]["decision"]]}


def run(a,sheet,tmp):
    # Load the same isolated build helpers as the three-request protocol check.
    manifest=dict(s.split("  ",1)[::-1] for s in (ROOT/"SHA256SUMS.txt").read_text("utf8").splitlines())
    path=ROOT/"check_swap.py"
    for p in (path,Path(__file__).resolve()):
        require(manifest.get(p.name)==digest(p.read_bytes()),"restore the original script")
    spec=importlib.util.spec_from_file_location("gamecue_swap",path)
    tool=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    require(1<=a.port<=65535 and tool.MODEL.fullmatch(a.model) and not any(x in a.model for x in (":/","//","..")),
            "invalid loopback port or model ID")
    require(1<=a.timeout_ms<=15000,"use a budget of 1..15000 ms")
    host=shutil.which("dotnet")
    require(host,".NET 10 SDK required")
    src=["CSharp/Runtime/"+n+".cs" for n in tool.PROBES["story"]]+["swap/Beats.cs.txt"]
    for name in src:
        data=tool.checked_source(manifest,name)
        (tmp/Path(name).name.removesuffix(".txt")).write_bytes(data)
    (tmp/"Test.csproj").write_text(tool.PROJECT,"utf8")
    (tmp/"NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>","utf8")
    # The subprocess does not see the answer key or row IDs, even on the local machine.
    requests=sheet
    if a.order_check:
        requests=sheet+[{**b,"choices":b["choices"][::-1]} for b in sheet]
    (tmp/"markers.json").write_bytes(encode([{k:v for k,v in b.items() if k not in ("id","accept")} for b in requests]))
    flags=["-p:ImportDirectoryBuildProps=false","-p:ImportDirectoryBuildTargets=false"]
    tool.run([host,"restore","Test.csproj","--configfile","NuGet.Config",*flags],tmp,step="restore")
    tool.run([host,"build","Test.csproj","--no-restore","-c","Release","-warnaserror",*flags],tmp,step="build")
    reply=tool.run([host,"bin/Release/net10.0/Test.dll",str(a.port),a.model,str(a.timeout_ms)],tmp,
                   step="beat replay",timeout=20+len(requests)*(a.timeout_ms/1000+1))
    rows=[json.loads(line) for line in reply.stdout.splitlines() if line.strip()]
    pin=digest(encode({n:manifest[n] for n in [*src,"check_swap.py","compare_beats.py"]}))
    require(len(rows)==len(requests),"incomplete batch")
    extra={}
    if a.order_check:
        rows,reverse=rows[:len(sheet)],rows[len(sheet):]
        extra["orderCheck"]=order_check(sheet,rows,reverse)
    return {**extra,"format":FORMAT,"model":a.model,"weightsVerified":False,"host":"dotnet-loopback",
            "sheetSha256":digest(encode(sheet)),"probeSha256":pin,"budgetMs":a.timeout_ms,
            "rows":rows,"summary":assess(sheet,rows)}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    tasks=cli.add_subparsers(dest="task",required=True)
    replay=tasks.add_parser("run",help="send one request per beat to an explicit 127.0.0.1 endpoint")
    replay.add_argument("--port",type=int,required=True)
    replay.add_argument("--model",required=True)
    replay.add_argument("--order-check",action="store_true",help="also replay every beat with reversed choices, doubling the request count")
    replay.add_argument("--timeout-ms",type=int,default=3500)
    diff=tasks.add_parser("compare",help="compare two existing reports, no inference")
    diff.add_argument("--before",type=Path,required=True)
    diff.add_argument("--after",type=Path,required=True)
    for task in (replay,diff):
        task.add_argument("--sheet",type=Path,required=True)
        task.add_argument("--out",type=Path,required=True)
    a=cli.parse_args()
    if a.out.exists() or a.out.is_symlink() or not a.out.parent.is_dir():
        cli.error("choose a new output file")
    try:
        sheet=cases(a.sheet)
        if a.task=="run":
            with TemporaryDirectory(prefix="gamecue-beats-") as temp:
                result=run(a,sheet,Path(temp))
        else:
            result=compare(sheet,load(a.before),load(a.after))
        with a.out.open("xb") as stream:
            stream.write((json.dumps(result,indent=2)+"\n").encode())
        print(json.dumps(result.get("summary",result),sort_keys=True))
        if result.get("orderCheck"):
            check=result["orderCheck"]
            print("Reversed choices:",len(check["changes"]),"changed of",check["comparable"],"comparable")
            if check["summary"]["unavailable"]:
                return 2
        if a.task=="run" and result["summary"]["unavailable"]:
            return 2
    except (OSError,KeyError,ValueError,TypeError,RecursionError) as ex:
        cli.error(str(ex))
    return 0


if __name__=="__main__":
    sys.exit(main())
