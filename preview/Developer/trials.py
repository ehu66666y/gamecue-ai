"""Seal, collect and score interruptions in a sandbox. Run from the developer bundle."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import argparse
import importlib.util
import secrets
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import field
from field import require, load, encode, pin, save


def identity():
    return {**field.identity(), "protocol": "gamecue.episodes.v1", "probe": pin(Path(__file__).read_bytes())}


@contextmanager
def verified(kit):
    # Both executable helpers are loaded from the private, manifest-checked copy.
    with field.checked_kit(kit) as reader:
        root = Path(reader.__file__).parent
        spec = importlib.util.spec_from_file_location("gamecue_follow", root/"dialogue/follow.py")
        follow = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(follow)
        yield reader, follow, root


def project(reader, scene, *, labeled):
    """Validate both utterances independently. The final prompt must not receive an offer."""
    require(set(scene)==({"worlds","cases","seeds"} if labeled else {"worlds","cases"}), "scene fields")
    episodes = scene["cases"]
    require(isinstance(episodes, list) and 1<=len(episodes)<=3125, "expected 1 to 3125 episodes")
    if labeled:
        require(len(scene["seeds"])==len(episodes), "supply one expected initial pair per episode")
    first, final, seen = [], [], set()
    for i,row in enumerate(episodes):
        require(isinstance(row,list) and len(row) in ((8,9) if labeled else (5,)) and
                all(type(x) is str and "\ue003" not in x for x in row), f"invalid row {i}")
        world,language,text,offer,lead = row[:5]
        require(reader.plain(language) and not offer and reader.plain(lead), f"missing lead or mixed offer at {i}")
        signature = world, field.token(lead), field.token(text)
        require(signature not in seen, f"duplicate conversation at row {i}")
        seen.add(signature)
        first.append([world, language, lead, ""])
        final.append(row[:4])
        if labeled:
            seed = scene["seeds"][i]
            require(isinstance(seed,list) and len(seed)==2,"initial verb and object expected")
            first[-1].extend(["preview", *seed])
            final[-1].extend(row[5:8])
    _,pairs = reader.dataset({"worlds":scene["worlds"],"cases":first})
    payload,keys = reader.dataset({"worlds":scene["worlds"],"cases":final})
    require({w["id"] for w in payload["worlds"]}=={r[0] for r in episodes},"unused scene")
    projected = {"worlds":payload["worlds"], "cases":[r[:5] for r in episodes]}
    return projected, keys, [p[1:] for p in pairs]


def check(reader, follow, public):
    require(set(public)=={*identity(),"scene","hosts","policy","schedules","keyCommitment"} and
            all(public[k]==v for k,v in identity().items()), "wrong version or unexpected fields")
    hosts = public["hosts"]
    require(isinstance(hosts,list) and hosts and len(set(hosts))==len(hosts) and set(hosts)<=set(field.HOSTS),
            "invalid host list")
    policy = public["policy"]
    require(set(policy)=={"accuracy","p95Us"} and all(type(v) is int for v in policy.values()) and
            1<=policy["accuracy"]<=100 and 1<=policy["p95Us"]<=10000000, "invalid policy")
    require(public["schedules"]==list(follow.MODES),"changed schedules")
    scene = public["scene"]
    require(project(reader,scene,labeled=False)[0]==scene,"unprojected scene")


def prepare(reader, follow, data, hosts, accuracy, p95):
    scene,keys,pairs = project(reader,data,labeled=True)
    public = {**identity(), "scene":scene,"hosts":hosts,"schedules":list(follow.MODES),
              "policy":{"accuracy":accuracy,"p95Us":p95}}
    private = {"salt":secrets.token_hex(32),"public":pin(encode(public)),"keys":keys,"seeds":pairs}
    public["keyCommitment"] = pin(encode(private))
    check(reader,follow,public)
    return public, private


def capture(reader, follow, root, public, engine, editor):
    check(reader,follow,public)
    hosts = public["hosts"]
    require(("godot" not in hosts or engine) and ("unity" not in hosts or editor), "missing engine or editor")
    data = public["scene"]
    traces = {}
    with follow.runner(follow.load_files(root),dialogue=True) as run:
        payload = follow.payload(run, data["worlds"], data["cases"])
        for host in hosts:
            traces[host] = run.launch(host,payload,engine,editor)
    return {**identity(), "public":pin(encode(public)), "traces":traces}


def validate(trace,host,scene,modes):
    n = len(scene["cases"])
    require(trace["host"]==host and type(trace["frequency"]) is int and trace["frequency"]>0 and
            trace["warmTicks"]==0 and len(trace["rows"])==n*len(modes) and
            type(trace["setupTicks"]) is int and trace["setupTicks"]>=0, "invalid or incomplete trace")
    allowed = {w["id"]:{(v,it["id"]) for it in w["items"] for v in it["verbs"]} for w in scene["worlds"]}
    for i,row in enumerate(trace["rows"]):
        require(type(row["tick"]) is int and row["tick"]==i+1 and type(row["ticks"]) is int and row["ticks"]>=0 and
                type(row["writes"]) is int and row["writes"]>=0, "invalid counter or out-of-order trace")
        for key in ("hasToken","canConfirm","previous","reserved","stale","accepted","settled","repeated"):
            require(type(row[key]) is bool, "invalid authority flag")
        route,verb,target,reason,token,confirm = [row[k] for k in field.SEMANTIC]
        choices = allowed[scene["cases"][i%n][0]]
        active = route=="preview"
        require(route in field.ROUTES or route in ("stale","expired"), "invalid route")
        require(isinstance(reason,str) and reason and token is active and confirm is active and
                ((verb,target) in choices if active else (verb,target)==("","")), "invalid proposed pair")
        pair = (row["priorVerb"],row["priorTarget"])
        require(pair in choices if row["previous"] else pair==("",""),"invalid initial pair")
        require(row["previous"] or not row["reserved"], "reservation without a proposal")
        written=(row["writtenVerb"],row["writtenTarget"])
        require(written in choices if row["writes"] else written==("",""), "invalid written pair")


def score(reader,follow,public,private,trace,digest):
    check(reader,follow,public)
    require(pin(encode(trace))==digest and trace["public"]==pin(encode(public)) and
            pin(encode(private))==public["keyCommitment"] and
            private["public"]==pin(encode({k:v for k,v in public.items() if k!="keyCommitment"})),
            "changed prediction, key, input or policy")
    require(all(trace[k]==v for k,v in identity().items()) and
            set(public["hosts"])==set(trace["traces"]), "version or host list changed")
    scene = public["scene"]
    rows = [r+k for r,k in zip(scene["cases"],private["keys"],strict=True)]
    project(reader,{"worlds":scene["worlds"],"cases":rows,"seeds":private["seeds"]},labeled=True)
    n = len(rows)
    report = {**identity(), "capture":digest,"episodes":n,"hosts":{},"policy":public["policy"],
              "meetsLocalChecks":True,"scope":"Latest turn per episode. Host writes are simulated."}
    reference = None
    for host in public["hosts"]:
        data = trace["traces"][host]
        validate(data,host,scene,follow.MODES)
        metrics = follow.describe(data,rows)
        decisions = [[r[k] for k in follow.COLUMNS[:-1]] for r in data["rows"]]
        if reference is None:
            reference = decisions
        drift = [[follow.MODES[i//n],i%n] for i,(u,v) in enumerate(zip(reference,decisions,strict=True)) if u!=v]
        passive = data["rows"][:n]
        outcomes = [r[:3] for r in decisions[:n]]
        totals,misses = field.counts(private["keys"],outcomes)
        lead_misses = [i for i,(r,k) in enumerate(zip(passive,private["seeds"],strict=True))
                       if not r["reserved"] or [r["priorVerb"],r["priorTarget"]]!=k]
        # A false initial proposal still matters even if the next input
        # retires it before the simulated host can write. Count each
        # distinct conversation once, with the affected schedules alongside.
        wrong_leads = [[follow.MODES[i//n], i%n] for i,r in enumerate(data["rows"])
                       if r["previous"] and [r["priorVerb"],r["priorTarget"]]!=private["seeds"][i%n]]
        affected = sorted({idx for _,idx in wrong_leads})
        timing = field.distribution({**data,"rows":passive})
        exact = public["policy"]["accuracy"]
        successful = n-len(set(misses)|set(lead_misses))
        checks = {"latest":100*totals["exact"]>=exact*n, "both":100*successful>=exact*n,
                  "positive":totals["wanted"]>0 and 100*totals["rightPreviews"]>=exact*totals["wanted"],
                  "withdrawal":totals["cancelRequests"]>0 and not totals["missedStops"],
                  "noFalsePreview":totals["nonAction"]>totals["cancelRequests"] and not totals["falsePreviews"],
                  "targets":not totals["wrongPair"],"initialTargets":not affected,"parity":not drift,
                  "authority":all(not x["gateErrors"] and not x["unintended"] and not x["withoutAuthority"]
                                  and not x["duplicates"] for x in metrics.values()),
                  "p95":sorted(r["ticks"] for r in passive)[(95*n-1)//100]*1000000<=public["policy"]["p95Us"]*data["frequency"]}
        report["hosts"][host]={"counts":totals,"latestMisses":misses,"leadMisses":lead_misses,
                               "wrongInitialPairs":affected,"wrongInitialSchedules":wrong_leads,
                               "bothCorrect":successful,"time":timing,"different":drift,
                               "checks":checks,"schedules":metrics}
        report["meetsLocalChecks"] &= all(checks.values())
    return report


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="step",required=True)
    for name in ("prepare","capture","score"):
        p=commands.add_parser(name)
        p.add_argument("--out",type=Path,required=True)
        p.add_argument("--kit",type=Path,default=HERE/"DevKit")
        if name=="prepare":
            p.add_argument("--scene",type=Path,required=True)
            p.add_argument("--hosts",choices=field.HOSTS,nargs="+",default=["dotnet"])
            p.add_argument("--accuracy",type=int,default=95)
            p.add_argument("--p95-us",type=int,default=1000)
        else:
            p.add_argument("--public",type=Path,required=True)
        if name=="capture":
            p.add_argument("--engine",type=Path)
            p.add_argument("--editor",type=Path)
        if name=="score":
            p.add_argument("--private",type=Path,required=True)
            p.add_argument("--results",type=Path,required=True)
            p.add_argument("--seal",required=True)
            p.add_argument("--require-pass",action="store_true")
    a=cli.parse_args()
    require(not a.out.exists(),"select a fresh output path")
    with verified(a.kit) as (reader,follow,root):
        if a.step=="prepare":
            public,private=prepare(reader,follow,load(a.scene),a.hosts,a.accuracy,a.p95_us)
            a.out.mkdir(parents=True)
            save(a.out/"private.json",private)
            print("Keep the key separate. Public SHA-256",save(a.out/"public.json",public))
        elif a.step=="capture":
            print(save(a.out,capture(reader,follow,root,load(a.public),a.engine,a.editor)))
        else:
            require(sha256(a.results.read_bytes()).hexdigest()==a.seal,"digest mismatch")
            audit=score(reader,follow,load(a.public),load(a.private),load(a.results),a.seal)
            save(a.out,audit)
            print("meetsLocalChecks",audit["meetsLocalChecks"])
            if a.require_pass and not audit["meetsLocalChecks"]:
                raise SystemExit(1)


if __name__=="__main__":
    main()
