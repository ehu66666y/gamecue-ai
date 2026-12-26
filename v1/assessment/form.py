"""Neutral format checker for prospective, bilingual, synthetic dialogue sets."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import unicodedata

MAIN = {
    "named":(8,0,"preview"),"offered":(3,3,"preview"),"repair":(3,2,"preview"),"spatial":(4,2,"preview"),
    "cancel":(4,4,"cancel"),"ambiguous":(3,2,"clarify"),"report":(4,2,"none"),"aside":(3,1,"none")
}
NEXT = {
    "switch":(3,0,"preview"), "pronoun":(2,0,"preview"), "replace":(1,0,"preview"),
    "cancel":(3,0,"cancel"), "ambiguous":(1,0,"clarify"), "report":(1,0,"none"), "aside":(1,0,"none")
}
OPEN = ("worlds.json","masked.json","follow.json")
HIDDEN = ("cases.json","answers.json","seeds.json","README.md")
RATINGS = ("first.json","next.json","README.md")
ID = re.compile(r"[a-z][a-z0-9_]{0,30}\Z")


def check(ok,*parts):
    if not ok:
        raise ValueError(" ".join(map(str,parts)))


def unique(pairs):
    obj = dict(pairs)
    check(len(pairs) == len(obj), "duplicate JSON key")
    return obj


def load(path):
    check(path.is_file() and not path.is_symlink(), "expected ordinary file", path.name)
    raw = path.read_bytes()
    text = raw.decode("utf8")
    check(text==unicodedata.normalize("NFC",text) and "\r" not in text and text.endswith("\n"),"format",path.name)
    return json.loads(text,object_pairs_hook=unique) if path.suffix==".json" else text


def valid_text(text):
    return isinstance(text,str) and text.strip() and len(text.encode("utf-16-le"))<=512 and text.isprintable()


def signature(row):
    return sha256("\x1f".join(["edge10-v2",row[0],row[1],row[2]]).encode()).hexdigest()


def validate_catalog(worlds):
    check(len(worlds)==4 and len({w["id"] for w in worlds})==4,"world count")
    seen = set()
    permitted = {}
    for w in worlds:
        name = w["id"]
        check(set(w)=={"id","actor","addresses","verbs","items"} and ID.fullmatch(name),"world schema",name)
        check(ID.fullmatch(w["actor"]) and len(w["addresses"])==2 and len(w["verbs"])==4 and len(w["items"])==6,"catalog",name)
        for forms in [w["addresses"],*w["verbs"].values()]:
            check(isinstance(forms,list) and 2<=len(forms)<=64 and all(
                valid_text(x) and len(x.encode("utf-16-le"))<=128 and x==x.strip() and
                not any(c in x for c in ("<",">","\x60\x60\x60","\ue000","\ue001","\ue002","\ue003"))
                for x in forms),"unsupported actor or action forms",name)
        check(all(ID.fullmatch(x) for x in w["verbs"]),"bad verb id",name)
        permitted[name] = set()
        for it in w["items"]:
            check(set(it)=={"id","label","names","generation","verbs","distance","player_distance","horizontal","alignment"},"item schema",name)
            check(ID.fullmatch(it["id"]) and it["id"] not in seen and valid_text(it["label"]),"item id",name)
            seen.add(it["id"])
            check(1<=len(it["names"])<=16 and all(valid_text(x) for x in it["names"]),"aliases",it["id"])
            check(it["verbs"] and set(it["verbs"])<=set(w["verbs"]) and len(set(it["verbs"]))==len(it["verbs"]),"verbs",it["id"])
            check(type(it["generation"])==int and 1<=it["generation"]<=100000,"generation",it["id"])
            check(all(type(it[k]) in (int,float) and math.isfinite(it[k]) for k in ("horizontal","distance","player_distance","alignment"))
                  and 0<=it["distance"]<1000 and 0<=it["player_distance"]<1000 and -1<=it["alignment"]<=1 and abs(it["horizontal"])<1000,"coordinates",it["id"])
            permitted[name].update((v,it["id"]) for v in it["verbs"])
        check(set(v for v,target in permitted[name])==set(w["verbs"]),"unusable verb",name)
    return permitted


def public(folder):
    worlds,first,second = (load(folder/name) for name in OPEN)
    permitted = validate_catalog(worlds)
    for turns,size,n in ((first,4,256),(second,5,96)):
        check(isinstance(turns,list) and len(turns)==n,"size",size)
        for i,r in enumerate(turns):
            check(isinstance(r,list) and len(r)==size and all(isinstance(x,str) for x in r),"row shape",i)
            check(r[0] in permitted and r[1] in ("en","zh") and valid_text(r[2]),"text",i)
            check(not r[3] or (size==4 and any(v==r[3] for v,_ in permitted[r[0]])),"offer",i)
            check(size==4 or valid_text(r[4]),"lead",i)
        check(sorted(turns,key=signature)==turns,"sort order",size)
        check(Counter((r[0],r[1]) for r in turns)==Counter({(w,l):n//8 for w in permitted for l in ("en","zh")}),"locale totals")
    check(len({(r[0],r[2].strip().casefold()) for r in first+second})==352,"repeated input in one world")
    return worlds,first,second


def answer(key,available,*idx):
    check(isinstance(key,list) and all(type(x) is str for x in key),"key shape",*idx)
    check(len(key)==3 and key[0] in ("preview","clarify","cancel","none"),"decision",*idx)
    check(tuple(key[1:]) in available if key[0]=="preview" else key[1:]==["",""],"pair",*idx)


def validate(folder, *, review=False):
    worlds,first,second = public(folder/"open")
    permitted = validate_catalog(worlds)
    if review:
        for rows,name in zip((first,second),RATINGS[:2],strict=True):
            keys = load(folder/"review"/name)
            check(len(keys)==len(rows),"review size",name)
            for i,(r,k) in enumerate(zip(rows,keys,strict=True)):
                answer(k,permitted[r[0]],name,i)
        load(folder/"review"/RATINGS[-1])
        return
    seeds = load(folder/"sealed"/"seeds.json")
    check(len(seeds)==len(second),"seed count")
    for t,(rows,shape,name) in enumerate(zip((first,second),(MAIN,NEXT),HIDDEN[:2],strict=True)):
        marked = load(folder/"sealed"/name)
        check(len(marked)==len(rows),"length",name)
        counts = Counter()
        offers = Counter()
        for i,(r,c) in enumerate(zip(rows,marked,strict=True)):
            check(len(c)==len(r)+4 and c[:-4]==r and c[-1] in shape,"projection",name,i)
            answer(c[-4:-1],permitted[c[0]],name,i)
            check(shape[c[-1]][2]==c[-4],"group",name,i)
            idx = (c[0],c[1],c[-1])
            counts[idx] += 1
            offers[idx] += bool(c[3])
            if t:
                check(isinstance(seeds[i],list) and len(seeds[i])==2 and tuple(seeds[i]) in permitted[c[0]],"seed pair",i)
                v,target = seeds[i]
                if c[-1]=="switch":
                    check(c[-3]==v and c[-2]!=target,"switch",i)
                if c[-1]=="pronoun":
                    check(c[-3]!=v and c[-2]==target,"pronoun",i)
                if c[-1]=="replace":
                    check(c[-3]!=v and c[-2]!=target,"replace",i)
        for w in permitted:
            for lang in ("en","zh"):
                for group,(n,m,route) in shape.items():
                    key = (w,lang,group)
                    check(counts[key]==n and offers[key]==m,"group totals",name,*key)
    load(folder/"sealed"/"README.md")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("--review",action="store_true")
    a = p.parse_args()
    validate(a.directory,review=a.review)
    for section,names in ((("review",RATINGS),) if a.review else (("open",OPEN),("sealed",HIDDEN))):
        for filename in names:
            key = section+"/"+filename
            print(sha256((a.directory/key).read_bytes()).hexdigest(),key)
