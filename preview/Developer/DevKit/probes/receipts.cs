using System;
using System.Collections.Generic;
using System.IO;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

static class Receipts
{
    static int checks, writes, starts, verified;
    static void Need(bool ok, string label)
    {
        if (!ok) throw new Exception(label);
        ++checks;
    }

    static TurnContext Look(long version = 1, bool covered = false, bool allowed = true)
    {
        var desk = new ObservedItem("v", version, "vase", new[]{allowed ? "label":"move"},
            Array.Empty<string>(),new[]{"花瓶"},1,0.5f);
        return new TurnContext("reader",1,covered ? Array.Empty<ObservedItem>() : new[]{desk});
    }

    static string Allow(Interaction action) => action.Verb == "label" && action.Target.Id == "v" ? "" : "wrong";

    static void Main()
    {
        var bytes = File.ReadAllBytes("speech.bin");
        var model = new SpeechHead(bytes);
        foreach (int index in new[]{0, 7, 12, bytes.Length-1, bytes.Length/2})
        {
            var copy=(byte[])bytes.Clone();
            copy[index]^=1;
            bool refused=false;
            try { new SpeechHead(copy); } catch (InvalidDataException) { refused=true; }
            Need(refused,"integrity");
        }
        var verbs = new Dictionary<string,string[]> { {"label",new[]{"label","贴签"}} };
        foreach (string ask in new[]{"Label the vase.","帮我把花瓶贴签。","I need this vase for work tomorrow. Can you label it?"})
        for (int m=0;m<14;++m)
        {
            var flow = new SpeechReader(model, new InteractionSession(1),verbs,null,4);
            var old = flow.Ask(ask,Look(),1);
            Need(old.CanConfirm && old.TargetId=="v" && old.Token!="","first preview");
            if (m==1 || m==2 || m==3 || m==9)
            {
                string[] next = {"","Stop!","The sign reads: label the vase.","早餐想吃什么？"};
                var fresh = flow.Ask(m==9 ? ask : next[m],Look(),2);
                Need(!old.CanConfirm && old.Token!=fresh.Token && fresh.CanConfirm==(m==9),"prior retired");
            }
            var view = m==4 ? Look(2) : m==5 ? Look(1,true) : Look();
            string Gate(Interaction action)
            {
                if (m==8 && action.State=="preview" || m==10 && action.State=="running") flow.Invalidate();
                return m==6 ? "denied" : Allow(action);
            }
            bool begin=flow.Confirm(old,view,m==7?5:2,Gate);
            Need(begin==(m==0 || m>=10),"confirmation");
            if (begin) ++starts;
            Need(!flow.Confirm(old,view,2,Gate),"second start");
            int before=writes;
            bool Apply(Interaction command)
            {
                ++writes;
                if (m==13) flow.Invalidate();
                return m!=12 && Allow(command)=="";
            }
            bool done=flow.Settle(old,m==11?Look(1,false,false):Look(),3,Gate,Apply);
            Need(done==(m==0),"acknowledgement");
            if (done) ++verified;
            Need(!flow.Settle(old,Look(),4,Gate,Apply),"second effect");
            Need(writes-before==(m==0 || m>=12 ? 1:0),"effect count");
        }
        Console.WriteLine($"RECEIPTS {checks} {starts} {writes} {verified}");
    }
}
