"""Split an annotated local scene, collect label-free predictions and score a saved receipt."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
import unicodedata

HERE = Path(__file__).resolve().parent
KIT = "94dc8653378f09e9623ff98bec45926d8913abf9dbba54734063009f1a2a41c0"
HOSTS = ("dotnet", "godot", "unity")
SEMANTIC = ("route", "verb", "target", "reason", "hasToken", "canConfirm")
ROUTES = ("preview", "clarify", "cancel", "none")
PROTOCOL = "gamecue.field.v1"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    values = dict(pairs)
    require(len(values) == len(pairs), "duplicate JSON key")
    return values


def load(path):
    return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode()


def pin(raw):
    return sha256(raw).hexdigest()


def save(path, obj):
    data = encode(obj)
    with path.open("xb") as out:
        out.write(data)
    return pin(data)


def identity():
    return {"protocol": PROTOCOL, "tool": pin(Path(__file__).read_bytes()), "kit": KIT}


@contextmanager
def checked_kit(source):
    """Execute only the pinned teaching kit. Extra project files never enter the compiler."""
    manifest = (source/"SHA256SUMS.txt").read_bytes()
    require(pin(manifest) == KIT, "This command requires the original preview DevKit. Edit a scene copy only.")
    with TemporaryDirectory(prefix="gamecue-field-") as td:
        root = Path(td)
        for entry in manifest.decode().splitlines():
            digest, name = entry.split("  ",1)
            raw = (source/name).read_bytes()
            require(pin(raw) == digest, "Changed kit file " + name)
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as fp:
                fp.write(raw)
        (root / "SHA256SUMS.txt").write_bytes(manifest)
        spec = importlib.util.spec_from_file_location("gamecue_pinned_reader", root / "run.py")
        reader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reader)
        yield reader


def token(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def split(reader, source, hosts, p95_us, accuracy):
    require(hosts and len(set(hosts)) == len(hosts) and set(hosts) <= set(HOSTS), "invalid host list")
    require(1 <= p95_us <= 10000000 and 1 <= accuracy <= 100, "check the P95 or accuracy goal")
    payload, keys = reader.dataset(source)
    require(all(len(k)==3 for k in keys), "Every case needs route, verb and target. Use empty strings where needed.")
    scenes = {w["id"]: w for w in payload["worlds"]}
    require({t[0] for t in payload["turns"]} == set(scenes), "each scene must have at least one question")
    seen = set()
    for idx, (scene, lang, line, offer) in enumerate(payload["turns"]):
        require(lang.strip() and reader.plain(lang), f"missing language tag at row {idx}")
        # A different language tag alone must not multiply the score.
        key = scene, token(line), offer
        require(key not in seen, f"duplicated input at row {idx} in the same scene and offer")
        seen.add(key)
    # The host sees only the public projected world and the first four input fields.
    policy = {"exactPercent": accuracy, "positivePercent": accuracy, "p95Us": p95_us}
    public = {**identity(), "hosts": hosts, "policy": policy,
              "scene": {"worlds": payload["worlds"], "cases": payload["turns"]}}
    private = {"salt":secrets.token_hex(32), "public": pin(encode(public)), "key": keys}
    return {**public, "keyCommitment":pin(encode(private))}, private


def collect(reader, public, engine=None, editor=None):
    require(all(public[k] == v for k,v in identity().items()), "wrong runner or kit")
    require(set(public)=={*identity(), "hosts", "policy", "scene", "keyCommitment"}, "unexpected public fields")
    names = public["hosts"]
    require(names and len(names)==len(set(names)) and set(names)<=set(HOSTS), "unexpected host")
    require(("godot" not in names or engine) and ("unity" not in names or editor), "missing engine or editor")
    payload, keys = reader.dataset(public["scene"])
    require(not any(keys) and public["scene"] == {"worlds":payload["worlds"],"cases":payload["turns"]},
            "use the masked scene produced by prepare")
    payload["prewarm"] = False
    observations = {}
    for host in names:
        observations[host] = reader.launch(host, payload, engine, editor)
    return {**identity(), "public":pin(encode(public)), "traces":observations}


def counts(wants, predictions):
    metrics = Counter({k:0 for k in ("total","exact","wanted","rightPreviews","falsePreviews","wrongPair",
                                     "cancelRequests","missedStops","falseStops","clarifications","nonAction")})
    misses=[]
    for i,(k,p) in enumerate(zip(wants,predictions,strict=True)):
        preview = k[0]=="preview"
        metrics.update(total=1, exact=int(k==p), wanted=int(preview), rightPreviews=int(preview and k==p),
                       nonAction=int(not preview), falsePreviews=int(not preview and p[0]=="preview"),
                       wrongPair=int(preview and p[0]=="preview" and k!=p), cancelRequests=int(k[0]=="cancel"),
                       missedStops=int(k[0]=="cancel" and p[0]!="cancel"),
                       falseStops=int(k[0]!="cancel" and p[0]=="cancel"),
                       clarifications=int(p[0]=="clarify"))
        if p != k:
            misses.append(i)
    return dict(metrics), misses


def validate(trace, host, public):
    cases=public["scene"]["cases"]
    allowed = {w["id"]:{(v,o["id"]) for o in w["items"] for v in o["verbs"]} for w in public["scene"]["worlds"]}
    require(trace["host"]==host and type(trace["frequency"]) is int and trace["frequency"]>0 and
            trace["warmTicks"]==0 and len(trace["rows"])==len(cases), "incomplete or warmed trace")
    actual=[]
    for i,(row,case) in enumerate(zip(trace["rows"],cases,strict=True)):
        require(type(row["tick"]) is int and row["tick"]==i+1 and type(row["ticks"]) is int and row["ticks"]>=0,
                "invalid row order or clock")
        outcome=[row[k] for k in SEMANTIC]
        route,verb,item,reason,receipt,permit=outcome
        active=route=="preview"
        require(route in ROUTES and isinstance(reason,str) and reason and
                all(isinstance(v,str) for v in (verb,item)) and receipt is active and permit is active,
                "invalid route or authority flags")
        require((verb,item) in allowed[case[0]] if active else not verb and not item, "unexpected action")
        actual.append(outcome)
    return actual


def distribution(trace):
    times=[r["ticks"] for r in trace["rows"]]
    freq=trace["frequency"]
    def us(n):
        return round(1e6*n/freq, 4)
    ordered=sorted(times)
    measures={f"p{p}Us":us(ordered[(len(ordered)*p-1)//100]) for p in (50,95,99,100)}
    measures.update(firstUs=us(times[0]), setupUs=us(trace["setupTicks"]))
    return measures


def grade(public, private, result, digest):
    require(pin(encode(result))==digest, "The prediction receipt changed after collection.")
    require(pin(encode(public))==result["public"] and
            pin(encode(private))==public["keyCommitment"] and
            pin(encode({k:v for k,v in public.items() if k!="keyCommitment"}))==private["public"],
            "The questions, key or evaluation policy differ from the commitment.")
    require(all(public[k]==result[k]==v for k,v in identity().items()), "tool version changed")
    require(set(public["hosts"])==set(result["traces"]), "missing or extra host")
    cases=public["scene"]["cases"]
    by_world=defaultdict(list)
    for i,t in enumerate(cases):
        by_world[t[0]].append(i)
    policy=public["policy"]
    output={**identity(), "capture":digest, "questionCount":len(cases), "policy":policy,"hosts":{}}
    reference=None
    passed=True
    for host in public["hosts"]:
        trace=result["traces"][host]
        semantic=validate(trace,host,public)
        predicted=[s[:3] for s in semantic]
        keys=private["key"]
        n,misses=counts(keys,predicted)
        if reference is None:
            reference=semantic
        drift=[i for i,(a,b) in enumerate(zip(reference,semantic,strict=True)) if a!=b]
        # Compare raw ticks before rounding the value displayed to the developer.
        p95=sorted(r["ticks"] for r in trace["rows"])[(95*len(cases)-1)//100]
        checks={"exact":100*n["exact"]>=policy["exactPercent"]*n["total"],
                "rightPreview":n["wanted"]>0 and 100*n["rightPreviews"]>=policy["positivePercent"]*n["wanted"],
                "withdrawal":n["cancelRequests"]>0 and n["missedStops"]==0,
                "noFalsePreview":n["nonAction"]>n["cancelRequests"] and n["falsePreviews"]==0,
                "rightPair":n["wrongPair"]==0, "agreement":not drift,
                "p95":p95*1000000<=policy["p95Us"]*trace["frequency"]}
        worlds={world:counts([keys[i] for i in ix],[predicted[i] for i in ix])[0]
                for world,ix in by_world.items()}
        passed &= all(checks.values())
        output["hosts"][host]={"counts":n,"casesMissed":misses,"differs":drift,"worlds":worlds,
                               "time":distribution(trace),"checks":checks}
    output.update(meetsLocalChecks=passed, scope="Only this supplied set. No end-to-end effects measured.")
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    for name in ("prepare","capture","score"):
        sub=commands.add_parser(name)
        sub.add_argument("--out",type=Path,required=True,help="unused directory for prepare, unused file otherwise")
        if name!="score":
            sub.add_argument("--kit",type=Path,default=HERE/"DevKit")
        if name=="prepare":
            sub.add_argument("--scene",type=Path,required=True)
            sub.add_argument("--hosts",nargs="+",choices=HOSTS,default=["dotnet"])
            sub.add_argument("--p95-us",type=int,default=1000)
            sub.add_argument("--accuracy",type=int,default=95)
        else:
            sub.add_argument("--public",type=Path,required=True)
        if name=="capture":
            sub.add_argument("--engine",type=Path,help="trusted Godot 4.8 console")
            sub.add_argument("--editor",type=Path,help="Unity 2022.3 editor path for the compiler and Mono")
        if name=="score":
            sub.add_argument("--private",type=Path,required=True)
            sub.add_argument("--results",type=Path,required=True)
            sub.add_argument("--seal",required=True,help="digest printed before the answer key was revealed")
            sub.add_argument("--require-pass",action="store_true")
    args=parser.parse_args()
    require(not args.out.exists(), "choose a new output path")
    if args.command=="prepare":
        with checked_kit(args.kit) as reader:
            public, private=split(reader,load(args.scene),args.hosts,args.p95_us,args.accuracy)
        args.out.mkdir(parents=True)
        save(args.out/"private.json",private)
        digest=save(args.out/"public.json",public)
        print("Keep private.json separate. Public SHA-256",digest)
    elif args.command=="capture":
        require(args.out.parent.is_dir(), "create the capture parent directory first")
        with checked_kit(args.kit) as reader:
            result=collect(reader, load(args.public), args.engine, args.editor)
        print(save(args.out,result))
    else:
        result=args.results.read_bytes()
        require(pin(result)==args.seal, "prediction file differs from the saved SHA-256")
        scores=grade(load(args.public),load(args.private),json.loads(result,object_pairs_hook=unique),args.seal)
        save(args.out,scores)
        for name,host in scores["hosts"].items():
            n=host["counts"]
            print(name, f'{n["exact"]}/{n["total"]}',"false preview",n["falsePreviews"],
                  "wrong pairs",n["wrongPair"],"missed stops",n["missedStops"],"P95 us",host["time"]["p95Us"],
                  "unmet",[k for k,v in host["checks"].items() if not v])
        print("Local checks passed",scores["meetsLocalChecks"],"on",len(load(args.private)["key"]),"supplied cases.")
        if args.require_pass and not scores["meetsLocalChecks"]:
            return 1
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as err:
        sys.exit(f"field check failed ({err})")
