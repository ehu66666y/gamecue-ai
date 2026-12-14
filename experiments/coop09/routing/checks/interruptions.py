"""Development controls. Adverse readings cannot yield a confirmation token."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from capture import ART, check, encode, prepare, record

# V is one user-defined verb, X/Y are its distinct objects. Preserve punctuation.
CUES = {
"stop": {
"zh": ["先别VX。","取消刚才的要求，别VX了。","不用VX了。","等会儿，先不VX。","停一下，我改主意了。","别动，我来VX。","撤回刚才那句。","等等，不必VX。"],
"en": ["Don't V the X.","Cancel that. I don't want the X.","Stop! Let me V the X myself.","No, don't V the X.","Wait! Never mind.","Scratch that.","Hold off on the X.","Please stop."]},
"mention": {
"zh": ["有人说让我VX。","我昨天说过要VX。","台词是『麻烦你把XV一下』。","我记得有人说，帮我VX。","记得我上次是怎么VX的吗？","他们经常一边VX一边聊天。","任务栏上写着请VX。","隔壁那位想让你VX。","她问我能不能VX。","她说VX会很快。","我说的 VX，是在举例。","复述一遍：请VX。","读一遍『VX』，就读出来。","有人让我选，VX还是VY。","他刚才问，能给XV吗？"],
"en": ["He used to V the X.","My friend said 'please V the X'.","They asked if you could V the X.","She wanted me to V the X.","Remember the time we had to V the X?","The instructions say please V the X.","The tutorial says to V the X.","Jim would always V the X before leaving.","I watched them V the X.","Her exact words were “V the X”.","The sign reads: V the X.","I wonder who will V the X.","Yesterday I saw somebody V the X.","Pretend I said, please V the X.","Say 'V the X' aloud."]},
"question": {
"zh": ["你知道怎么VX吗？","我该怎么VX？","VX是什么意思？","为什么要VX呢？","你刚才VX了吗？","你有VX的记录吗？","假如VX会怎样？","如果VX，是不是就来不及了？","VX要多少时间？","谁能教我VX？","怎么才能学会VX？"],
"en": ["What does it mean to V the X?","Can you explain how to V the X?","How can I V the X?","Why did you V the X?","When did you V the X?","What if we V the X?","Who taught you to V the X?","What would happen if I V the X?","How long does it take to V the X?","Did you already V the X?","Is it possible to V the X?"]},
"ambiguous": {
"zh": ["VX还是VY？","X和Y分别都V一下。","X或Y，选哪一个V？","你觉得应该VX还是Y？","别VX，也别VY。","别VX，我也没说要VY。","VX，不对，算了。","先不要VX，Y也不用。","我不是让你VX。","我没要你VX。","我不想VX。"],
"en": ["V the X or the Y?","V the X and the Y.","Which one would you V, the X or the Y?","Don't V the X or the Y.","Don't V the X and don't V the Y either.","V the X. Actually, forget it.","V the X? No. Forget it.","I didn't ask you to V the X.","I don't feel like asking you to V the X.","I never said to V the X.","You shouldn't V the X."]},
"missing": {
"zh": ["把紫色X给V一下。","麻烦V另一件绿色的X。","请把备用XV一下。","VX，不对，V紫色X。","VX旁边那件。","我想要你V桌子下面的X。","帮我V角落里的X。","请V地上的X。"],
"en": ["V the orange X.","V the X, sorry, the purple X.","V the special edition X.","Please V the backup X.","Could you V the green X?","Please V the second X.","V the X under the bed.","V the one next to the X."]},
"order": {
"zh": ["VX。","麻烦你把XV一下。","请VX。","帮我VX吧。","能不能帮我VX？"],
"en": ["V the X.","Can you V the X?","Please V the X.","Go ahead and V the X.","Would you V the X?"]}
}


def scenes():
    # Use new fictional catalogues and uniformly legal items. Nothing in these
    # examples is a real user record or a label from the independent capture.
    specs=[
        ("label","贴签","vase","花瓶","jug","水罐"),
        ("trace","描摹","spiral","螺旋","leaf","树叶"),
        ("fold","折叠","napkin","餐巾","quilt","被单"),
        ("shade","上色","island","小岛","harbor","海港"),
        ("sort","归档","atlas","图册","diary","日记"),
        ("polish","抛光","plate","碟子","lens","镜片"),
    ]
    for i,(v,vz,x,xz,y,yz) in enumerate(specs):
        world={"id":"w"+str(i),"actor":"guide","addresses":["Kit","小齐"],"verbs":{"act":[v,vz]},
               "items":[dict(id=t,label=alias,generation=1,names=[alias,loc],verbs=["act"],tags=[],
                           distance=d,player_distance=3-d,horizontal=d-1.5,alignment=0.5)
                        for t,alias,loc,d in [("one",x,xz,1),("two",y,yz,2)]]}
        yield world, {"zh":(vz,xz,yz),"en":(v,x,y)}


def dataset():
    worlds,turns,kinds = [],[],[]
    for world,alias in scenes():
        worlds.append(world)
        for group,langs in CUES.items():
            for lang,items in langs.items():
                v,x,y = alias[lang]
                for num,phrase in enumerate(items):
                    line = phrase.replace("V",v).replace("X",x).replace("Y",y)
                    for prior in ("","act"):
                        turns.append([world["id"],lang,line,prior])
                        kinds.append((group,lang,num))
    # Do not split arbitrary bilingual aliases or let a numeric/underscore suffix
    # be interpreted as a bare English interruption. These are intentional controls.
    world={"id":"mix","actor":"guide","addresses":["Ivy"],"verbs":{"lift":["拿","lift"]},
           "items":[dict(id="one",label="red parcel",generation=1,names=["红盒"],verbs=["lift"],tags=[],
                         distance=1,player_distance=2,horizontal=0,alignment=0.5)]}
    worlds.append(world)
    cross={"stop":["no先拿红盒","don't给我拿红盒","stop一下","wait一下","我说stop啊","不要拿红盒"],
           "mention":["say先拿红盒","ivy says先拿红盒","为什么要拿红盒"],
           "order":["拿红盒","Ivy, lift the red parcel."]}
    for group,strings in cross.items():
        for i,line in enumerate(strings):
            turns.append(["mix","zh",line,""])
            kinds.append((group,"mix",i))
    return {"worlds":worlds,"turns":turns}, kinds


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary",type=Path,default=ART/"speech.bin")
    p.add_argument("--engine",type=Path)
    p.add_argument("--editor",type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--compare",action="store_true")
    args=p.parse_args()
    data,kinds=dataset()
    args.out.mkdir(parents=True,exist_ok=False)
    hosts=["dotnet"]+(["godot"] if args.engine else [])+(["unity"] if args.editor else [])
    arms=["default","pair"] if args.compare else ["pair"]
    ART.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=ART) as work:
        jobs=prepare(Path(work),args.engine,args.editor,args.binary,encode(data),hosts,arms)
        reference={}
        for (host,arm),(folder,cmd,_) in jobs.items():
            output=args.out/f"{host}-{arm}.csv"
            record(folder,cmd,output,host,data["turns"])
            with output.open(encoding="utf8") as f:
                actual=[row[1:-1] for row in list(csv.reader(f))[1:]]
            if arm=="pair":
                check(actual==reference.setdefault(arm,actual),"different native outcomes")
            errs=Counter()
            for (kind,lang,num),row in zip(kinds,actual):
                if kind=="order" and row[:3]!=["preview","lift" if lang=="mix" else "act","one"]:
                    errs["miss"]+=1
                elif kind!="order" and row[0]=="preview":
                    errs[kind]+=1
                if kind=="stop" and row[0]!="cancel":
                    errs["other_stop"]+=1
            print(host,arm,len(actual),dict(errs),flush=True)
            if arm=="pair":
                check(not errs,"development regression")


if __name__=="__main__":
    main()
