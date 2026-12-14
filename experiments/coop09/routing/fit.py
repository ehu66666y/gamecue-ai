"""Learn a portable int8 speech-act gate from developer-authored command examples."""
from __future__ import annotations
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import re
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CORPORA = ("transfer07", "transfer07b", "transfer07c", "panels08/D", "follow08/E", "confirmation08/F", "launch08/G")
CLASSES = ("preview","clarify","cancel","none","missing")
VERB, ITEM, NAME = 0xE000, 0xE001, 0xE002
MASK = (1 << 31)-1


def normalize(value):
    folded = value.strip().lower().translate(str.maketrans("’‘，、。！？　；：","'',,.!? ;:"))
    return re.sub(" +"," ",folded)


def mark(world, utterance):
    """Keep only roles in the utterance, with positions resolving to current visible options."""
    text = normalize(utterance)
    matches = {}
    def word(c):
        return "a"<=c<="z" or "0"<=c<="9" or c=="_"
    def tag(aliases, role, key):
        for v in aliases:
            label=normalize(v)
            if not label:
                continue
            p = text.find(label)
            while p>=0:
                end = p+len(label)
                if (not p or not word(text[p-1]) or not word(text[p])) and (
                        end==len(text) or not word(text[end-1]) or not word(text[end])):
                    if p not in matches or matches[p][0]<end:
                        matches[p] = [end, role, set(), label]
                    best = matches[p]
                    if best[0]==end:
                        if best[1]!=role:
                            best[1]=0
                        best[2].add(key)
                p=text.find(label,p+1)
    for action, aliases in world["verbs"].items():
        tag(aliases,VERB,action)
    tag(world.get("addresses",()),NAME,"")
    for it in world["items"]:
        tag([it["label"],*it.get("names",())],ITEM,it["id"])
    spans=[]
    masked=[]
    p=0
    while p<len(text):
        if p in matches:
            end, role, keys, label = matches[p]
            spans.append((role,sorted(keys),label,len(masked)))
            masked.append(chr(role))
            p=end
        else:
            masked.append(text[p])
            p+=1
    return "".join(masked),spans


def features(line, offered):
    # Hash token n-grams, not examples or object names. CJK characters count as tokens.
    found={}
    def add(k, weight):
        found[k]=weight
    tokens=[0x10001]
    word=0
    for c in line+" ":
        n=ord(c)
        if "a"<=c<="z" or "0"<=c<="9" or c in "_'":
            word = (word*131+n)&MASK
            continue
        if word:
            tokens.append(200000+word)
            word=0
        if n>32:
            tokens.append(n)
    tokens.append(0x10002)
    for i,x in enumerate(tokens):
        v=1777
        for j in range(i,min(i+3,len(tokens))):
            v=(v*65537+tokens[j])&MASK
            add(v, 2 if j==i else 1)
    # Distinguish short replies to an open question from free conversation.
    count = min(2,line.count(chr(ITEM))) + 3*min(2,line.count(chr(VERB)))
    key = 1 if offered else 0
    q = int("?" in line)
    size = 0 if len(tokens)<6 else 1 if len(tokens)<10 else 2 if len(tokens)<17 else 3
    add(-1,2)
    add(-3-key,3)
    add(-10-count,3)
    add(-30-10*key-count,4)
    add(-50-count-10*key-20*q,2)
    add(-100-10*size-count,2)
    add(-150-q,2)
    add(-160-size,2)
    roles=[t-VERB+1 for t in tokens if t in (VERB,ITEM)]
    if roles:
        add(-200-roles[0],2)
        add(-210-roles[-1],2)
    return found


def samples(worlds, cases, omissions=True):
    scene={w["id"]:w for w in worlds}
    for entry in cases:
        world,language,prompt,prior,kind,verb,target=entry[:7]
        view=scene[world]
        line,hits=mark(view,prompt)
        yield features(line,bool(prior)),CLASSES.index(kind),1.0
        if omissions and kind=="preview" and any(t==ITEM and target in keys for t,keys,_,_ in hits):
            narrow={**view,"items":[it for it in view["items"] if it["id"]!=target]}
            reduced,_=mark(narrow,prompt)
            if reduced!=line:
                yield features(reduced,bool(prior)),CLASSES.index("missing"),0.55


def train(examples, passes=17, minimum=2, seed=382901):
    df=Counter(k for row,_,_ in examples for k in row)
    keys=sorted(k for k,n in df.items() if n>=minimum)
    positions={k:i for i,k in enumerate(keys)}
    weights=[[0.0]*len(CLASSES) for _ in keys]
    totals=[[0.0]*len(CLASSES) for _ in keys]
    table=[([(positions[k],v) for k,v in x.items() if k in positions],label,scale) for x,label,scale in examples]
    rng=random.Random(seed)
    for turn in range(passes):
        rng.shuffle(table)
        rate = 0.022/(1.0+turn*0.13)
        for x,y,scale in table:
            a=b=c=d=e=0.0
            for k,v in x:
                w=weights[k]
                a+=w[0]*v
                b+=w[1]*v
                c+=w[2]*v
                d+=w[3]*v
                e+=w[4]*v
            peak=max(a,b,c,d,e)
            mass=[math.exp(t-peak) for t in (a,b,c,d,e)]
            z=sum(mass)
            alpha=rate*scale
            diff=[-alpha*f/z for f in mass]
            diff[y]+=alpha
            p,q,r,s,t=diff
            for k,v in x:
                w=weights[k]
                w[0]+=p*v
                w[1]+=q*v
                w[2]+=r*v
                w[3]+=s*v
                w[4]+=t*v
        if turn>=passes//2:
            for row,target in zip(weights,totals):
                for j,val in enumerate(row):
                    target[j]+=val
    size=passes-passes//2
    scale=127/max(abs(x)/size for row in totals for x in row)
    result={}
    for key,row in zip(keys,totals):
        vector=[round(x/size*scale) for x in row]
        if any(vector):
            result[key]=vector
    return round(scale,3),result


def predict(model, line, prior):
    factor,table=model
    sums=[0]*len(CLASSES)
    for k,val in features(line,bool(prior)).items():
        if k in table:
            for i,w in enumerate(table[k]):
                sums[i]+=w*val
    return [round(s/factor,3) for s in sums]


def capsule(corpora):
    """One output pair for the entire deployment. No per-world lookup or language ID."""
    base, contrast = [], []
    for corpus in corpora:
        def read(name):
            return json.loads((corpus/f"{name}.json").read_text(encoding="utf-8-sig"))
        worlds, cases = read("worlds"), read("cases")
        if not worlds or len({w["id"] for w in worlds})!=len(worlds) or not cases:
            raise ValueError("Expected at least one unique world and nonempty cases")
        for row in cases:
            if row[4] not in CLASSES[:4] or any(chr(t) in row[2] for t in (VERB, ITEM, NAME)):
                raise ValueError("Use public route labels and literal text")
        base.extend(samples(worlds, cases, omissions=False))
        contrast.extend(samples(worlds, cases))
    if len(base)<16 or len({row[1] for row in base})<4:
        raise ValueError("Need examples of all four routes (16+ total)")
    a, plain = train(base)
    b, missing = train(contrast)
    keys = sorted(plain.keys() | missing.keys())
    if not 1 <= len(keys) <= 65536:
        raise ValueError("Feature budget exceeded, raise the minimum document frequency")
    body = bytearray(struct.pack("<4sIII", b"GC09", round(a*1000), round(b*1000), len(keys)))
    empty = [0]*5
    for k in keys:
        body.extend(struct.pack("<i10b", k, *plain.get(k, empty), *missing.get(k, empty)))
    data = bytes(body) + sha256(body).digest()
    return data, {"rows":len(base), "withdrawals":len(contrast)-len(base), "features":len(keys),
                  "bytes":len(data), "sha256":sha256(data).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", type=Path, action="append", help="Directory with worlds.json and cases.json (repeatable)")
    p.add_argument("--out", type=Path, default=ROOT/".artifacts/coop09-router/speech.bin")
    opt = p.parse_args()
    dirs = opt.corpus or [ROOT/"benchmarks"/d for d in CORPORA]
    model, report = capsule(dirs)
    if opt.out.suffix != ".bin":
        p.error("Write a .bin data file outside the Git index")
    opt.out.parent.mkdir(parents=True, exist_ok=True)
    opt.out.write_bytes(model)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
