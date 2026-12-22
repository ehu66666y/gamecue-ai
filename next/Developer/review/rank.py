"""Order local field previews for manual review. Does not authorize or execute anything."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


V,N,A = "\ue000","\ue001","\ue002"
VERB,ITEM,NAME = map(ord,(V,N,A))
HERE = Path(__file__).resolve().parent
SAFE_KEY = re.compile("[a-z0-9_.:-]{1,80}",re.ASCII)
MAX_FILE = 16 * 1024 * 1024
WEIGHTS = "3876b1bbe6848b247373d1288e2c201480767dcda900bdcbf97b758c0f65ac01"


def require(ok,message):
    if not ok:
        raise ValueError(message)


def unique(entries):
    obj = dict(entries)
    require(len(obj)==len(entries), "duplicate key")
    return obj


def read(path, digest=""):
    require(path.is_file() and path.stat().st_size<=MAX_FILE,"file size or type")
    with path.open("rb") as src:
        data = src.read(MAX_FILE+1)
    require(len(data)<=MAX_FILE, "over limit")
    if digest:
        require(sha256(data).hexdigest()==digest,"unexpected digest")
    return json.loads(data.decode("utf8"),object_pairs_hook=unique)


# Keep the same longest public spelling as in the offline fitting process.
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


# Slots only. Shared tokens refer to more than one catalog entry.
CLUES={
"past":r"上回|上次|之前|昨天|当时|过|刚才|原来|那天|以前|上个|方才|当初|\b(?:before|earlier|then|once|did|was|were|last|had|ago|used|yesterday)\b|\b[a-z]{2,}ed\b",
"edit":r"不对|还是|换|错|改|算了|不[是要]|说的|应该是|我的意思|算啦|后面|\b(?:mean|meant|sorry|instead|rather|nope|actually|nah|wait|hang|other|not|wrong|no)\b",
"direct":r"请|帮|给|麻烦|来[个一下]|能不能|你把|吧|一下|先|呗|\b(?:can|could|will|would|please|mind|let|let's|go|give|you)\b",
"self":r"我(?:的|来|自己|会|要|负责)|归我|我管|\b(?:me|myself|ourselves|my|i|we|us)\b",
"third":r"他|她|人家|那位|说|听说|听见|得知|看来|\b(?:he|she|they|them|us|him|her|asking|asked|said|says|heard|told|thought)\b",
"neg":r"没|不|别|撤|停|不要|等等|取消|错|先慢|否|暂|还没|\b(?:no|wait|never|nothing|not|hold|stop|skip|cancel|forget|without|leave)\b|n't",
"scope":r"如果|要是|前提|之后|再说|以前|完成|或者|等到|\b(?:if|when|after|before|once|unless|until|whether|either|or)\b",
"later":r"然后|后面|再来|以后|再|接着|现在|刚刚|已经|过会|一会儿|明天|\b(?:now|again|then|later|earlier|already|still|tomorrow|today)\b",
"opinion":r"觉得|看[起来上]|听[起来上]|搁|想法|味道|喜欢|\b(?:nice|great|good|look|looks|seems|smells|feels|fine|like|pretty|right|best|think|love)\b",
"spatial":r"最|左|右|远|近|边|旁|前|后|隔壁|\b(?:left|right|nearest|closest|near|far|farther|farthest|furthest|side|next|beside|between)\b",
}
CLUES={k:re.compile(v)for k,v in CLUES.items()}


def keys(text,phase,op,target,why,world):
    masked,hits=mark(world,text)
    line=masked.strip(" ,.!;")
    result={"bias","mode="+phase,"basis="+why}
    if re.search("[一-鿿]",line):result.add("zh")
    if "?" in masked:result.add("query")
    if A in line:result.add("address")
    punctuation=[i for i,x in enumerate(line) if x in ".,;!?…"]
    result.add("parts"+str(min(len(punctuation),3)))
    result.add("shape="+"".join(x for x in line if x in (N,V))[:6])
    for role, desired,stem in [(N,target,"object"),(V,op,"operation")]:
        mentions=[(ids,i)for r,ids,_,i in hits if r==ord(role)]
        eligible=[i for ids,i in mentions if desired in ids]
        result.add(stem+".span"+str(min(3,len(mentions))))
        if any(len(ids)>1 for ids,_ in mentions):result.add(stem+".shared")
        if mentions and not eligible: result.add(stem+".foreign")
        if len(mentions)>1:
            if mentions[0][0]!=mentions[-1][0]:result.add(stem+".conflict")
            if desired in mentions[-1][0]:result.add(stem+".last")
            if desired in mentions[0][0]:result.add(stem+".first")
        if eligible and punctuation and eligible[-1]<punctuation[-1]:
            result.add(stem+".early")
            tail=line[punctuation[-1]+1:]
            result.update(stem+"."+k for k,p in CLUES.items() if p.search(tail))
        if not eligible: result.add(stem+".implicit")
    for k,p in CLUES.items():
        m=p.search(line)
        if m:
            result.add(k)
            if punctuation:result.add(k+(".after" if m.start()>punctuation[-1] else ".before"))
    words=re.findall("[a-z']+|[^. ,;?!a-z0-9]",line)
    result.add("size"+str(min(len(words)//4,4)))
    return tuple(sorted(result))



def text_ok(value,length=256):
    return (isinstance(value,str) and 0<len(value)<=length and
            not re.search("[\0-\x1f\ud800-\udfff\ue000-\uf8ff]",value))


def check_room(world):
    def terms(lst):
        require(isinstance(lst,list) and len(lst)<=256 and
                all(text_ok(v) for v in lst),"invalid names")
        return len(lst)

    require(isinstance(world,dict) and text_ok(world["id"]) and
            isinstance(world["verbs"],dict) and 0<len(world["verbs"])<=128 and
            isinstance(world["items"],list) and len(world["items"])<=128,"invalid scene")
    total=terms(world.get("addresses",[]))
    for op,words in world["verbs"].items():
        require(text_ok(op),"bad action id")
        total+=terms(words)
    known=set()
    allowed=set()
    for item in world["items"]:
        key=item["id"]
        require(text_ok(key) and key not in known and text_ok(item["label"]),"object identity")
        known.add(key)
        total+=terms(item.get("names",[]))+1
        require(isinstance(item["verbs"],list) and len(item["verbs"])<=128,"action list")
        for op in item["verbs"]:
            require(op in world["verbs"],"unregistered action")
            allowed.add((op,key))
    require(total<=4096, "catalog too large")
    return allowed,total


def report(public, result, weights, limit):
    require(type(limit) is int and 1<=limit<=8192,"budget is a count from 1 to 8192")
    require(public["protocol"]==result["protocol"]=="gamecue.field.v1","expected field capture")
    require(public["kit"]==result["kit"] and public["tool"]==result["tool"],"identity changed")
    require(isinstance(public["hosts"],list) and 0<len(public["hosts"])<=3 and
            len(set(public["hosts"]))==len(public["hosts"]) and
            set(public["hosts"])==set(result["traces"])<= {"dotnet","godot","unity"},
            "missing or unexpected host")
    runs = result["traces"]
    cases=public["scene"]["cases"]
    rooms=public["scene"]["worlds"]
    require(isinstance(cases,list) and 1<=len(cases)<=8192 and
            isinstance(rooms,list) and 1<=len(rooms)<=256,"unexpected field volume")
    catalogs={}
    for room in rooms:
        allowed,total=check_room(room)
        require(room["id"] not in catalogs,"duplicate room")
        catalogs[room["id"]]=(room,allowed,total)
    for host,run in runs.items():
        require(run["host"]==host and len(run["rows"])==len(cases) and
                type(run["warmTicks"]) is int and run["warmTicks"]==0,"expected complete cold trace")
    queue=[]
    scanned=0
    for index,(room,lang,text,offered) in enumerate(cases):
        require(room in catalogs and lang in ("zh","en") and text_ok(text),"invalid case")
        world,allowed,n=catalogs[room]
        require(offered=="" or offered in world["verbs"],"invalid offer")
        seen=set()
        priority=[]
        for run in runs.values():
            row=run["rows"][index]
            route,op,target,reason=(row[k] for k in ("route","verb","target","reason"))
            require(type(row["tick"]) is int and row["tick"]==index+1,"case order")
            require(route in ("none","clarify","cancel","preview") and
                    isinstance(reason,str) and SAFE_KEY.fullmatch(reason),"unknown observation")
            live=route=="preview"
            require(row["hasToken"] is live and row["canConfirm"] is live and
                    ((op,target) in allowed if live else op==target==""), "invalid fields")
            seen.add((route,op,target,reason))
            if live:
                scanned+=n
                require(scanned<=3_000_000, "split large captures")
                signals=keys(text,"offer" if offered else "request",op,target,reason,world)
                priority.append(sum(weights.get(k,0) for k in signals))
        if len(seen)>1 or priority:
            queue.append((int(len(seen)>1),max(priority,default=0),index+1))
    # Output only row numbers. A review budget never clears the remaining rows.
    queue.sort(key=lambda x:(-x[0],-x[1],x[2]))
    return {"format":"gamecue.review-list.v1","eligible":len(queue),
            "hostDifferences":sum(a for a,_,_ in queue),
            "review":[{"row":idx,"hostDifference":bool(a)} for a,_,idx in queue[:limit]]}


def check(args):
    require(re.fullmatch("[a-f0-9]{64}",args.seal),"expected SHA-256 from capture")
    result=read(args.results,args.seal)
    require(re.fullmatch("[a-f0-9]{64}",result["public"]),"missing input digest")
    public=read(args.public,result["public"])
    weights=read(HERE/"weights.json",WEIGHTS)
    require(all(type(v) is int and -127<=v<=127 for v in weights.values()),"damaged weights")
    return report(public,result,weights,args.limit)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("public","results"):
        cli.add_argument("--"+name,type=Path,required=True)
    cli.add_argument("--seal",required=True)
    cli.add_argument("--limit",type=int,default=10,help="maximum number of rows to suggest")
    try:
        print(json.dumps(check(cli.parse_args()),indent=2))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError,AttributeError):
        cli.error("Invalid or incompatible capture. Check the public file, capture digest and kit.")
