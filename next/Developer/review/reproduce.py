"""Reproduce panel-grouped checks and a signed int8 priority table. Standard library only."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import math
import random

HERE=Path(__file__).resolve().parent


def fit(rows, seed=441, epochs=12):
    rng=random.Random(seed)
    counts=Counter(k for x,y,g in rows for k in x)
    weights={k:0.0 for k,n in counts.items() if n>=5}
    weights["bias"]=-4.0
    vi={k:2. for k in weights}
    rows=[([k for k in x if k in weights],y) for x,y,g in rows]
    for _ in range(epochs):
        rng.shuffle(rows)
        for x,y in rows:
            pred=1/(1+math.exp(-sum(weights[k] for k in x)))
            error=pred-y
            for k in x:
                grad=error+(0. if k=="bias" else 2.5*weights[k]/counts[k])
                vi[k]+=grad*grad
                weights[k]-=.14*grad/math.sqrt(vi[k])
    # The units are ordinal. Neither logits nor ranks are probabilities.
    scale=127/max(abs(w) for w in weights.values())
    return {k:round(v*scale) for k,v in weights.items() if round(v*scale)}


def summarize(held,weights):
    scored=[(sum(weights.get(k,0) for k in x),y) for x,y,_ in held]
    scored.sort(key=lambda r:-r[0])
    return {"previews":len(held),"wrong":sum(y for _,y in scored),"budgets":{
        str(p): [math.ceil(len(scored)*p/100),sum(y for _,y in scored[:math.ceil(len(scored)*p/100)])]
        for p in (1,3,5,10,20)}}


def evaluate(data):
    order=data["panels"]
    features=data["features"]
    rows=[([features[i] for i in codes],y,g) for g,y,codes in data["rows"]]
    if len(set(order))!=len(order) or {g for x,y,g in rows}!=set(order):
        raise ValueError("panel index")
    folds=[]
    for i in range(5):
        test=[g for j,g in enumerate(order) if (j//2)%5==i]
        model=fit([row for row in rows if row[2] not in test])
        judged=summarize([row for row in rows if row[2] in test],model)
        folds.append({"test":test,**judged})
    total={p:[sum(row["budgets"][p][j] for row in folds) for j in (0,1)]
           for p in folds[0]["budgets"]}
    # Also check the newest series using only fits from the previous series.
    early=[r for r in rows if not r[2].startswith("3")]
    late=[r for r in rows if r[2].startswith("3")]
    return {"folds":folds,"pooled":total,"earlierToLater":summarize(late,fit(early)),
            "n":len(rows),"wrong":sum(y for _,y,_ in rows)},fit(rows)


def encode(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf8")


def check():
    raw=(HERE/"cases.json").read_bytes()
    if sha256(raw).hexdigest()!="57d366b63a3bfb148d8e721e4fc95e04e2fd98a5a7bd5e3143d64b5e638948f8":
        raise ValueError("unexpected fitting set")
    record,weights=evaluate(json.loads(raw))
    for key,value in (("metrics",record),("weights",weights)):
        if encode(value)!=(HERE/(key+".json")).read_bytes():
            raise ValueError("reproduction mismatch "+key)
    print("Verified",record["n"],"previews and",len(weights),"int8 coefficients")


if __name__=="__main__":
    check()
