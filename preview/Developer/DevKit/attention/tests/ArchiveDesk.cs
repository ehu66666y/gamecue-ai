using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

// A teaching consumer. The host counts simulated writes, never physical actuation.
sealed class ArchiveDesk
{
    static readonly Dictionary<string,string[]> Verbs = new Dictionary<string,string[]>
    {
        ["index"] = new[] { "index", "编目" }
    };
    static readonly string[] Names = { "", "lei", "ami" };
    static readonly string[] Cases =
    {
        "commit", "stop", "covered", "replaced", "permission", "lost_ack", "stop_in_guard", "reload",
        "expired", "scene", "peer_view", "topic", "duplicate", "moved", "deny_confirmation", "stop_before_award",
        "withdrawal", "stale_frame", "replace_at_guard", "close_at_guard", "twin", "missed_round", "reobserve", "before_start"
    };

    ClaimRoom room;
    ClueJournal[] journals;
    readonly ObservationBudget budget = new ObservationBudget(1,2,2,1);
    readonly int[] seq = new int[3];
    readonly PerceptionFrame[] views = new PerceptionFrame[3];
    readonly ScopedTurn[] displays = new ScopedTurn[3];
    readonly int mode, expected;
    readonly bool reverse, zh;
    int effects, guards, observations;
    bool verified, began;

    ArchiveDesk(int scenario, bool flipped, int priority, bool chinese)
    {
        mode = scenario;
        reverse = flipped;
        expected = priority;
        zh = chinese;
        Load(1);
    }

    void Require(bool result, string why)
    {
        if (!result) throw new InvalidOperationException($"{Cases[mode]} reverse={reverse} first={expected} zh={zh}: {why}");
    }

    void Load(int epoch)
    {
        room = new ClaimRoom(epoch, 2, 2);
        var session = new ClueJournal.Session(17);
        journals = new ClueJournal[3];
        for (int i=1; i<=2; ++i)
        {
            Require(room.Register(i, Names[i], Verbs), "bind");
            Require(budget.Bind(epoch, i, 1, 1), "budget binding");
            journals[i] = new ClueJournal(23, i, 1, session);
        }
        Require(!room.Register(2,"duplicate",Verbs), "seat collision");
        Require(room.Publish("sheet.blue",1,true,0), "publish");
    }

    PerceptionFrame Look(int actor, int tick, string change = "")
    {
        ++observations;
        var list = new List<ObservedItem> {
            new ObservedItem("sheet.blue",change=="swap" ? 2:1,"Blue sketch",new[] {"index"},
                             Array.Empty<string>(),new[] {"blue sketch","蓝色素描"}, change=="moved" ? 4:1,0)
        };
        if (change=="twin")
            list.Add(new ObservedItem("sheet.copy",1,"Blue sketch",new[] {"index"},Array.Empty<string>(),
                                      new[] {"blue sketch","蓝色素描"},1,0));
        var events = change=="covered" ? new[] {Percept.Sound("left",30)} : list.Select(x=>Percept.Sight(x)).ToArray();
        var view = room.Senses(actor).Sample(Names[actor],room.Epoch,change=="scene"?2:1,
                                             tick,++seq[actor],events,list.ToArray());
        Require(view.Valid, "malformed view");
        return view;
    }

    string Ask => zh ? "编目蓝色素描。" : "Index the blue sketch.";

    void Gather()
    {
        // Only Lei has a direct sighting. A coarse bearing changes what Ami investigates.
        var eye = Look(1,0);
        Require(eye.Items.Length==1, "no sighting");
        int seqA = journals[1].Observe(0,20,ClueJournal.Sight,ClueJournal.West,2);
        int seqB = journals[2].HearFrom(journals[1],seqA,1);
        Require(seqB>0 && journals[2].HearFrom(journals[1],seqA,1)==0 &&
                journals[1].HearFrom(journals[2],seqB,1)==0, "relay or duplicate");
        var hint = journals[2].Read(1).Single();
        var dark = Look(2,1,"covered");
        var hidden = room.Commands(2).Ask(Ask,dark);
        Require(hint.Origin == ClueJournal.Hint && hint.SourceActor==1 && hint.Age==1 &&
                dark.Items.Length==0 && !hidden.CanConfirm && hidden.TargetId=="" &&
                !room.Offer(2,hidden,dark), "hint became a target");
        Require(budget.Offer(1,2,1,1,hint.Direction,1,4,1,true)=="queued", "enqueue look");
        Require(budget.Offer(1,1,1,1,hint.Direction,1,4)=="queued", "enqueue peer");
        Require(budget.Stop(1,1,1,2), "manual stop");
        var report=budget.Step(2,request=>views[request.Actor]=Look(request.Actor,2));
        Require(report.Dispatched==1 && views[1]==null && views[2]?.Items.Length==1, "wrong observer");
        views[1]=Look(1,2);
        for(int i=1;i<=2;++i)
        {
            displays[i]=room.Commands(i).Ask(Ask,views[i]);
            Require(displays[i].CanConfirm && displays[i].TargetId=="sheet.blue","missing preview");
        }
        Require(!room.Offer(1,displays[2],views[1]) && !room.Offer(1,displays[1],views[2]),"foreign consent");
        for(int j=0;j<2;++j)
        {
            int i=reverse ? 2-j : 1+j;
            Require(room.Offer(i,displays[i],views[i],expected==2 && i==2 ? 2:1,5), "consent");
            Require(!room.Offer(i,displays[i],views[i],3,100),"duplicate refreshed lease");
        }
    }

    string Guard(Interaction action)
    {
        ++guards;
        Require(action.Actor==Names[expected] && action.Verb=="index" &&
                action.Target.Id=="sheet.blue" && action.Target.Generation==1,"wrong command");
        if (action.State=="preview" && mode==14) return "denied";
        if (action.State=="running")
        {
            if (mode==4) return "denied";
            if (mode==6) room.Interrupt(expected);
            if (mode==18) Look(expected,4,"swap");
            if (mode==19) room.Dispose();
        }
        return "";
    }

    bool Apply(Interaction action)
    {
        Require(action.Target.Id=="sheet.blue" && action.Target.Generation==1 &&
                action.Actor==Names[expected] && action.Verb=="index" && room.Held==0, "effect gate");
        ++effects;
        return mode!=5; // a write took place, but its acknowledgement never arrived
    }

    void Reload()
    {
        ClaimRoom former=room;
        var old=journals;
        byte[] a=old[1].Save(4), b=old[2].Save(4);
        var stale=Look(expected,4);
        former.Dispose();
        Require(former.Held==0 && !former.Settle(expected,displays[expected],stale,Guard,Apply),"old room live");
        Require(budget.Reset(2),"budget reset");
        Load(2);
        Require(journals[1].Restore(a,4) && journals[2].Restore(b,4) && journals[2].Read(4).Single().Age==4,"restore clue");
        int late=old[1].Observe(4,10,ClueJournal.Sight,ClueJournal.East);
        Require(late!=0 && journals[2].HearFrom(old[1],late,4)==0,"old peer leak");
        Require(!room.Settle(expected,displays[expected],Look(expected,4),Guard,Apply),"saved consent");
        Require(!room.Commands(2).Ask(Ask,Look(2,5,"covered")).CanConfirm,"memory is not sight");
    }

    string Exercise()
    {
        Gather();
        int other=3-expected;
        if(mode==15) room.Interrupt(expected);
        int granted=room.Resolve(mode==21?3:2);
        if(mode==15)
        {
            Require(granted==1 && room.Commands(other).Current?.CanConfirm==true,"remaining bid");
            room.Interrupt(other);
        }
        else if(mode==21) Require(granted==0,"missed deadline rolled over");
        else
        {
            Require(granted==1 && room.Held==1 && room.Resolve(2)==-1, "one award");
            Require(!room.Confirm(other,displays[other],Look(other,3),Guard),"loser started");
            if(mode==23) room.Interrupt(expected);
            began=room.Confirm(expected,displays[expected],Look(expected,3),Guard);
            Require(began==(mode!=14 && mode!=23), "start");
            if(mode==12) Require(!room.Confirm(expected,displays[expected],Look(expected,3),Guard),"double confirmation");
            if(mode==7) Reload();
            else
            {
                if(mode==1) room.Interrupt(expected);
                if(mode==3) Require(room.Publish("sheet.blue",2,true,4),"replacement");
                if(mode==11 || mode==16)
                {
                    var changed=room.Commands(expected).Ask(mode==11 ? "What do birds eat?" : "stop",Look(expected,4));
                    Require(!changed.CanConfirm && (mode!=16 || changed.Route=="cancel"),"new input");
                }
                string change=mode==2?"covered":mode==3?"swap":mode==9?"scene":mode==13?"moved":mode==20?"twin":"";
                int tick=mode==8?7:4;
                var view=Look(mode==10?other:expected,tick,change);
                if(mode==17 || mode==22)
                {
                    var fresh=Look(expected,tick);
                    if(mode==22) view=fresh;
                }
                verified=room.Settle(expected,displays[expected],view,Guard,Apply);
                if(!room.Closed)
                {
                    Require(!room.Settle(expected,displays[expected],Look(expected,tick,mode==9?"scene":""),Guard,Apply),"replay");
                    if(effects>0)
                    {
                        Require(!room.Publish("sheet.blue",1,true,tick),"same generation reopened");
                        Require(room.Publish("sheet.blue",2,true,tick),"cannot reconcile");
                    }
                }
            }
        }
        Require(effects==((mode==0||mode==5||mode==12||mode==22)?1:0),"attempt count");
        Require(verified==(mode==0||mode==12||mode==22),"verified count");
        Require(room.Held==0,"orphan award");
        room.Dispose();
        return $"{Cases[mode]},{(reverse?1:0)},{expected},{(zh?1:0)},{granted},{(began?1:0)},{guards},{effects},{(verified?1:0)},{observations}";
    }

    static void Main(string[] args)
    {
        using var log=new StreamWriter(args[0],false,new UTF8Encoding(false));
        log.WriteLine("case,reverse,favored,zh,granted,began,guards,effects,verified,observations");
        for(int i=0;i<Cases.Length;++i)
            for(int j=0;j<8;++j)
                log.WriteLine(new ArchiveDesk(i,(j&1)!=0,(j&2)!=0 ? 2:1,(j&4)!=0).Exercise());
        Console.WriteLine("ARCHIVE_OK 192");
    }
}
