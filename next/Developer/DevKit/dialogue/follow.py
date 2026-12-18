"""Drive real DialoguePort gates against a disposable host. No key is loaded at inference."""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import importlib.util
import json
import math
import sys

HERE = Path(__file__).resolve().parent
MODES = ("passive","all","before","after","denied","late_deny","changed","replace",
         "interrupt_guard","interrupt_write","new_input","roll_back","timeout","too_late","edit_frame","lost_ack")
PURGE = ("late_topic","retire","new_frame","smalltalk","withdraw","quota")
COLUMNS = ("route","verb","target","reason","hasToken","canConfirm","previous","reserved","stale",
           "accepted","settled","repeated","writes","writtenVerb","writtenTarget","priorVerb","priorTarget","ticks")

CS_ADDITIONS = """
        public bool previous { get; set; }
        public bool reserved { get; set; }
        public bool stale { get; set; }
        public bool accepted { get; set; }
        public bool settled { get; set; }
        public bool repeated { get; set; }
        public int writes { get; set; }
        public string writtenVerb { get; set; }
        public string writtenTarget { get; set; }
        public string priorVerb { get; set; }
        public string priorTarget { get; set; }
"""
CS_REPLACE = """
    static TurnContext Changed(TurnContext frame)
    {
        var items = new List<ObservedItem>();
        foreach (var it in frame.Items)
        {
            items.Add(new ObservedItem(it.Id, it.Generation+1, it.Label,
                new List<string>(it.Verbs).ToArray(), new List<string>(it.Tags).ToArray(),
                new List<string>(it.Names).ToArray(), it.Distance, it.Alignment));
        }
        return new TurnContext(frame.Actor,frame.Revision,items.ToArray(),frame.PlayerDistances,frame.Horizontal);
    }
"""
GD_PROBE = """
const Port := preload("res://addons/gamecue_reader/dialogue_port.gd")
class Probe extends RefCounted:
	var frame: Dictionary
	var mode: String
	var port: Port
	var allowed := true
	var interrupt := false
	var writes := 0
	var written_verb := ""
	var written_target := ""

	func look() -> Dictionary:
		return frame

	func replace() -> void:
		frame = frame.duplicate(true)
		for item: Dictionary in frame.items:
			item.generation += 1

	func gate(_command: Dictionary) -> String:
		if interrupt:
			port.stop()
		return "" if allowed else "denied"

	func apply(action: Dictionary) -> bool:
		writes += 1
		written_verb = action.verb
		written_target = action.target
		return mode != "lost_ack"
"""


def encode(v):
    return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def read(p):
    return json.loads(p.read_bytes())


def require(condition,message):
    if not condition:
        raise ValueError(message)


def source(files):
    cs = files["probes/reader.cs"].decode()
    gd = files["probes/reader.gd"].decode()
    a,b = cs.index("        int tick = 0;"),cs.index("        using (Stream sink")
    cs = cs[:a] + (HERE/"follow.cs.inc").read_text("utf8") + cs[b:]
    cs = cs.replace("    public static void Main()",CS_REPLACE+"\n    public static void Main()")
    cs = cs.replace("        public long ticks",CS_ADDITIONS+"        public long ticks")
    a,b = gd.index("\tvar rows := []"),gd.index("\tvar sink :=")
    gd = gd[:a]+(HERE/"follow.gd.inc").read_text("utf8")+"\n"+gd[b:]
    gd = gd.replace("func _init() -> void:",GD_PROBE+"\nfunc _init() -> void:")
    return {"probes/reader.cs":cs.encode(),"probes/reader.gd":gd.encode()}


@contextmanager
def runner(files, *, dialogue):
    # The original kit runner builds in a fresh folder. Only replace the test
    # probes. Never change runtime files, and never pass the expected labels.
    with TemporaryDirectory(prefix="gamecue-flow-") as raw:
        root = Path(raw)
        used = {**files,**(source(files) if dialogue else {})}
        for name, body in used.items():
            dst = root/name
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(body)
        specification = importlib.util.spec_from_file_location("flow_run",root/"run.py")
        run = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(run)
        yield run


def payload(run,worlds,turns,modes=MODES):
    require(all(isinstance(r,list) and len(r)==5 and all(isinstance(x,str) for x in r) for r in turns),"stripped dialogue")
    require(modes and all(m in (*MODES,*PURGE) for m in modes),"unknown schedule")
    data,_ = run.dataset({"worlds":worlds,"cases":[r[:4] for r in turns]})
    data["turns"] = [[*t,r[4],m] for m in modes for r,t in zip(turns,data["turns"],strict=True)]
    return data


def describe(trace,cases,modes=MODES):
    rows = trace["rows"]
    require(len(rows)==len(cases)*len(modes),"wrong trajectory size")
    table = {}
    for ix,m in enumerate(modes):
        batch = rows[ix*len(cases):(ix+1)*len(cases)]
        sums = Counter()
        misses = []
        times = []
        for i,(result,turn) in enumerate(zip(batch,cases,strict=True)):
            got = [result[k] for k in COLUMNS[:3]]
            wanted = turn[5:8]
            proposed, requested = got[0]=="preview",wanted[0]=="preview"
            writes = result["writes"]
            pair = [result["writtenVerb"],result["writtenTarget"]]
            times.append(1e6*result["ticks"]/trace["frequency"])
            sums["correct"] += got == wanted
            sums["proposals"] += proposed
            sums["positive"] += requested
            sums["matched"] += requested and got==wanted
            sums["wrongPair"] += proposed and requested and got!=wanted
            sums["falsePreview"] += proposed and not requested
            sums["withdrawals"] += wanted[0]=="cancel"
            sums["withdrawn"] += wanted[0]=="cancel" and got[0]=="cancel"
            sums["falseStops"] += got[0]=="cancel" and wanted[0]!="cancel"
            sums["hadLead"] += bool(turn[4])
            sums["leadAccepted"] += result["reserved"]
            sums["writes"] += writes
            sums["withoutAuthority"] += writes if m not in ("all","lost_ack") else 0
            sums["unintended"] += int(writes>0 and (not requested or pair!=wanted[1:]))
            sums["duplicates"] += max(0,writes-1)
            sums["stale"] += result["stale"]
            sums["confirmed"] += result["accepted"]
            sums["settled"] += result["settled"]
            good = m in ("all","lost_ack") and proposed
            if (result["stale"] or result["repeated"] or writes!=int(good) or
                pair!=(got[1:] if good else ["",""]) or result["settled"]!=(good and m=="all") or
                result["reserved"]!=result["previous"]):
                sums["gateErrors"] += 1
            if got!=wanted and m in ("passive","all"):
                misses.append([i,*got,result["reason"]])
        def p(pct):
            return round(sorted(times)[math.ceil(pct*len(times)/100)-1],3)
        table[m] = {**sums,"gateErrors":sums["gateErrors"],"n":len(batch),"misses":misses,
                    "firstUs":round(times[0],3),"latencyUs":{"p50":p(50),"p95":p(95),"p99":p(99)}}
    return table


def load_files(folder):
    files = {}
    for line in (folder/"SHA256SUMS.txt").read_text("utf8").splitlines():
        digest,name = line.split("  ",1)
        path = (folder/name).resolve()
        require(path.is_relative_to(folder.resolve()) and path.is_file(),"invalid manifest path")
        raw = path.read_bytes()
        require(sha256(raw).hexdigest()==digest,"changed local file "+name)
        files[name] = raw
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit",type=Path,required=True)
    p.add_argument("--scene",type=Path,default=HERE/"follow.json")
    p.add_argument("--engine",type=Path)
    p.add_argument("--editor",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--check",action="store_true")
    p.add_argument("--single",action="store_true",help="Use ordinary field.py cases without a preceding turn.")
    p.add_argument("--brief",action="store_true")
    args = p.parse_args()
    contents = read(args.scene)
    cases = [[*t[:4],"",*t[4:]] if args.single else t for t in contents["cases"]]
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    modes = MODES[:2] if args.brief else MODES
    document = {"columns":COLUMNS,"modes":modes,"hosts":{}}
    failed = False
    first = None
    with runner(load_files(args.kit),dialogue=True) as run:
        data = payload(run,contents["worlds"],[t[:5] for t in cases],modes)
        document["payload"] = sha256(encode(data)).hexdigest()
        for host in hosts:
            trace = run.launch(host,data,args.engine,args.editor)
            stats = describe(trace,cases,modes)
            current = [[r[k] for k in COLUMNS] for r in trace["rows"]]
            if first is None:
                first = current
            differences = [i for i,r in enumerate(current) if first[i][:-1]!=r[:-1]]
            print(host,stats["passive"]["correct"],"of",len(cases),
                  "unintended with consent",stats["all"]["unintended"],"parity",len(differences),
                  "gate errors",sum(s["gateErrors"] for s in stats.values()),stats["passive"]["latencyUs"])
            failed |= bool(differences or stats["passive"]["misses"] or stats["all"]["misses"] or
                           any(s["gateErrors"] for s in stats.values()))
            if host==hosts[0]:
                for i,*error in stats["passive"]["misses"][:40]:
                    print(i,cases[i][4],"→",cases[i][2],cases[i][5:8],error)
            document["hosts"][host] = {"rows":current,"stats":stats,"diff":differences,"frequency":trace["frequency"]}
    if args.out:
        with args.out.open("xb") as f:
            f.write(encode(document))
    if failed and args.check:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
