using System;
using System.Collections.Generic;
using System.IO;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

static class ReferenceChecks
{
    static int checks, mode, writes, phase;
    static string text, expected;
    static ReferencePort port;
    static bool toggle, axes, reject, refuse;

    static void Need(bool ok, string label)
    {
        if (!ok) throw new Exception(text+" #"+mode+" "+label);
        ++checks;
    }

    static ReferenceFrame Sample()
    {
        long generation = phase > 0 && mode == 10 ? 2 : 1;
        string actor = phase > 0 && mode == 20 ? "other" : "host";
        string name = mode == 19 ? "umbrella" : "red umbrella";
        var all = new List<ObservedItem> {
            new ObservedItem("r",generation,name,new[]{mode == 8 || mode == 16 && phase == 2 ? "inspect" : "give"},
                Array.Empty<string>(),new[]{"红伞"},9,0),
            new ObservedItem("b",1,mode == 19 ? "umbrella" : "blue umbrella",new[]{"give"},
                Array.Empty<string>(),new[]{"蓝伞"},1,1),
            new ObservedItem("tree",1,"tree",new[]{"inspect"},Array.Empty<string>()),
            new ObservedItem("bench",1,"bench",new[]{"inspect"},Array.Empty<string>())
        };
        if (mode == 7 || mode == 22 && phase > 0) all.RemoveAt(2);
        if (mode == 23 && phase > 0) all.Reverse();
        var player = new Dictionary<string,float>();
        var horizontal = new Dictionary<string,float>();
        foreach (var item in all)
        {
            player[item.Id] = item.Id=="b" ? 0.1f : item.Id=="r" ? 11 : 20;
            horizontal[item.Id] = item.Id=="b" ? -9 : item.Id=="r" ? 8 : 0;
        }
        var frame = axes ? new TurnContext(actor, mode == 14 && phase > 0 ? 2 : 1, all.ToArray(), player, horizontal)
            : new TurnContext(actor, mode == 14 && phase > 0 ? 2 : 1, all.ToArray());
        double x = mode == 1 || (mode == 13 && phase == 2) || toggle ? 9 :
            mode == 3 || mode == 18 || mode == 27 ? 5 : mode == 21 ? 5.0001 : 1;
        var points = new List<ReferencePoint> {
            new ReferencePoint("r",mode == 24 ? 4 : generation,2,0),
            new ReferencePoint("b",1,8,0),
            new ReferencePoint("tree",1,x,0),
            new ReferencePoint("bench",1,mode == 4 ? 2 : 9,0)
        };
        if (mode == 6) points.RemoveAt(1);
        if (mode == 25) points[2] = new ReferencePoint("tree",1,double.NaN,0);
        var refs = mode == 5 ? Array.Empty<string>() :
            (mode == 2 || mode == 4 || mode == 14 ? new[]{"tree","bench"} : new[]{"tree"});
        return new ReferenceFrame(frame, mode == 26 ? 4 : 0, mode == 9 ? 2 : 20,points.ToArray(),refs);
    }

    static string Guard(Interaction interaction)
    {
        if (mode == 17) port.Stop();
        if (mode == 15) toggle = true;
        return mode == 11 ? "forbidden" : "";
    }

    static bool Apply(Interaction action)
    {
        ++writes;
        return action.Verb == "give" && action.Target.Id == expected;
    }

    static void Run(SpeechHead model, string offer)
    {
        phase = writes = 0;
        toggle = false;
        expected = mode == 1 || mode == 2 || mode == 3 || mode == 8 || mode == 21 ? "b" : "r";
        var world = new InteractionSession(1);
        var reader = new SpeechReader(model,world,new Dictionary<string,string[]>{
            {"give",new[]{"递给我","递","give","bring","hand"}},{"inspect",new[]{"inspect","查看"}} });
        reader.SetGlossary(new SpeechGlossary(new[]{"umbrella","red umbrella","blue umbrella","红伞","蓝伞","tree","bench"}));
        if (refuse) reader.SetGlossary(new SpeechGlossary(new[]{"离它","nearest to it","closest to it"}));
        port = new ReferencePort(reader,Sample,Guard,Apply);
        var view = port.Ask(text,1,offer);
        Need(writes == 0 && !port.Running,"proposal has no effect");
        if (reject)
        {
            Need(view.Route!="preview" && view.TargetId=="" && view.Options.Count==0 &&
                 !port.Confirm(view,2) && !port.Settle(view,3) && writes==0,"no substitution "+view.Reason);
            return;
        }
        phase = 1;
        if (mode == 27 || mode == 28) world.Reset(2);
        if (mode == 5 || mode == 6 || mode == 7 || mode == 19 || mode >= 24 && mode <= 26)
        {
            Need(view.Route != "preview" && view.TargetId == "" && view.Options.Count == 0 &&
                !port.Confirm(view,2) && !port.Settle(view,3) && writes == 0,"no guess "+view.Route+" "+view.Reason);
            return;
        }
        if (mode == 2 || mode == 3 || mode == 14 || mode == 18 || mode == 21 || mode == 27)
        {
            bool anchor = mode == 2 || mode == 14;
            Need(view.Reason == (anchor ? "which_reference" : "which_object") && view.Options.Count == 2 &&
                !port.Confirm(view,2),"question "+view.Reason);
            var question = view;
            view = port.Select(view, mode == 18 ? "unknown" : anchor ? "bench" : "b",2);
            Need(port.Select(question,"r",2).Route == "stale","cannot replay a selection");
            if (mode == 14 || mode == 18 || mode == 27)
            {
                Need(view.Route == "stale" && port.Pending == null && writes == 0,"old question");
                return;
            }
        }
        Need(view.Route == "preview" && view.TargetId == expected && view.Verb == "give",
            view.Route+" "+view.Reason+" "+view.TargetId);
        if (mode == 12) Need(port.Ask("Stop!",2).Route == "cancel","withdraw");
        bool start = port.Confirm(view,2);
        bool blocked = mode >= 9 && mode <= 12 || mode == 15 || mode == 17 || mode == 20 || mode == 22 || mode == 28;
        Need(start != blocked && writes == 0,"confirm");
        phase = 2;
        bool success = !blocked && mode != 13 && mode != 16;
        Need(port.Settle(view,3) == success && !port.Settle(view,4) && !port.Running &&
            writes == (success ? 1 : 0),"finish only once");
    }

    static void Main()
    {
        var head = new SpeechHead(File.ReadAllBytes("speech.bin"));
        string[] phrases = {"递给我离它近的那一把", "把离它最近的那把递给我。", "Could you bring me the one closest to it?",
                            "Hand me the one nearest to it.", "离它近的那一把", "The one nearest to it."};
        for (int i=0; i<phrases.Length; ++i)
        {
            text = phrases[i];
            for (mode=0;mode<29;++mode) Run(head,i>=4 ? "give" : "");
        }
        Console.WriteLine("REFERENCE 174 "+checks);
        axes=true;
        for (int i=0; i<phrases.Length; ++i)
        {
            text=phrases[i];
            for (mode=0;mode<29;++mode) Run(head,i>=4 ? "give" : "");
        }
        axes=false;
        reject=true;
        mode=0;
        foreach (var denied in new[]{"把离我最近的那把递给我。", "给我递最左边那把。", "Bring me the one closest to me.", "Give me the rightmost one.", "递给我离它近的那把。算了，作废。", "别把离它最近的那把递给我。", "等我睡醒再递给我离它最近的那把。", "有人说过『把离它最近的那把递给我』吗？", "Do not hand me the one closest to it.", "Could you bring me the one closest to it? Never mind.", "If I call tomorrow, bring me the one closest to it.", "She said 'hand me the one nearest to it'.", "离它近的那把和最远的那把，先别动。", "Which umbrella is closer to it?", "The one closest to it.", "离它近的那一把。"})
        {
            text=denied;
            Run(head,"");
        }
        for (int i=0; i<phrases.Length; ++i)
        {
            text=phrases[i];
            if (i<4) Run(head,"inspect");
            refuse=true;
            Run(head,i>=4 ? "give" : "");
            refuse=false;
        }
        Console.WriteLine("ANCHOR_AXES 174 VETO 26 "+checks);
    }
}
