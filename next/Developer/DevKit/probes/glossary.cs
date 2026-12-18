using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

static class GlossaryChecks
{
    static int checks, writes;
    static readonly SpeechGlossary Book = new SpeechGlossary(new[] {
        "spool", "线轴", "spool rack", "线轴架", "  SPOOL　RACK ", "spool  rack"
    });

    static void Need(bool ok, string label)
    {
        if (!ok) throw new Exception($"check {checks+1}: {label}");
        ++checks;
    }

    static TurnContext Look(bool withRack = false)
    {
        var spool = new ObservedItem("s", 1, "spool", new[]{"label"},
            Array.Empty<string>(), new[]{"线轴"}, 1, 0.5f);
        var rack = new ObservedItem("r", 1, "Spool Rack", new[]{"label"},
            Array.Empty<string>(), new[]{"线轴架"}, 2, 0.5f);
        return new TurnContext("keeper", 1, withRack ? new[]{spool, rack} : new[]{spool});
    }

    static bool Invalid(string[] words)
    {
        try { new SpeechGlossary(words); }
        catch (ArgumentException) { return true; }
        return false;
    }

    static void Vocabulary()
    {
        Need(Book.Count == 4, "fold and deduplicate");
        var all = Enumerable.Range(0,4096).Select(i => "bin" + i).ToArray();
        Need(new SpeechGlossary(all).Count == 4096, "maximum count");
        Need(Invalid(all.Concat(new[]{"bin0"}).ToArray()), "limit before deduplication");
        string wide = String.Concat(Enumerable.Repeat("\U0001F341", 48));
        Need(new SpeechGlossary(new[]{wide}).Count == 1, "96 UTF-16 units");
        foreach (var word in new[]{null, "", "   ", wide+"x", "a\tb", "a\u007fb", "a\u0085b",
                                   "a\ue000b", "a\ue001b", "a\ue002b"})
            Need(Invalid(new[]{"valid",word}), "bad noun");
        Need(Invalid(Array.Empty<string>()), "empty glossary");
        Need(Invalid(null), "missing glossary");
        var frame = Look();
        Need(Book.Missing("",frame) && Book.Missing(" ",frame), "blank input");
        Need(Book.Missing(null,frame) && Book.Missing("spool",null), "bad input or frame");
        string longLine = wide + new string('x',160);
        Need(!Book.Missing(longLine,frame) && Book.Missing(longLine+"x",frame), "256 UTF-16 units");
        foreach (string line in new[]{"(SPOOL　RACK)！", "spool, spool rack.", "先看线轴、再看线轴架。"})
        {
            Need(Book.Missing(line,frame), "longest match or later match");
            Need(!Book.Missing(line,Look(true)), "visible label or alias");
            Need(Book.Missing(line,frame), "visibility not retained");
        }
        foreach (string line in new[]{"respool rack", "spool racks", "spool rack2", "_spool rack", "spool rack_v2"})
            Need(!Book.Missing(line,frame), "literal ASCII boundary");
    }

    static void Private(SpeechReader.Result shown)
    {
        string values = String.Join("|", typeof(SpeechReader.Result).GetProperties()
            .Select(p => p.GetValue(shown)?.ToString())).ToLowerInvariant();
        Need(!values.Contains("spool") && !values.Contains("rack") &&
             !values.Contains("线轴") && !values.Contains("架"), "public receipt exposed a name");
    }

    static void Preview(SpeechReader.Result shown, string target)
    {
        Need(shown.Route == "preview" && shown.Verb == "label" && shown.TargetId == target &&
             shown.Token != "" && shown.CanConfirm, "preview " + target);
        Private(shown);
    }

    static string Gate(Interaction cmd) => cmd.Verb == "label" &&
        (cmd.Target.Id == "s" || cmd.Target.Id == "r") ? "" : "wrong";

    static bool Apply(Interaction cmd)
    {
        ++writes;
        return Gate(cmd) == "" && cmd.Target.Id == "r";
    }

    static void Retired(SpeechReader flow, SpeechReader.Result shown, long tick)
    {
        int before = writes;
        Need(!shown.CanConfirm && !flow.Confirm(shown,Look(),tick,Gate), "stale start");
        Need(!flow.Settle(shown,Look(),tick+1,Gate,Apply) && writes == before, "stale write");
    }

    static void Exercise(SpeechHead model, string shortAsk, string longAsk, string stop, string inlineStop)
    {
        var verbs = new Dictionary<string,string[]> {{"label",new[]{"label","贴签"}}};
        var flow = new SpeechReader(model, new InteractionSession(1), verbs);
        var incomplete = new SpeechGlossary(new[]{"spool","线轴"});
        // Same live frame and request. Only a registered longer term can veto the short alias.
        flow.SetGlossary(incomplete);
        var unknown = flow.Ask(longAsk,Look(),1);
        Preview(unknown,"s");
        flow.SetGlossary(Book);
        Retired(flow,unknown,2);
        var old = flow.Ask(shortAsk,Look(),4);
        Preview(old,"s");
        var held = flow.Ask(longAsk,Look(),5);
        Need(held.Route == "clarify" && held.Reason == "check_reference" &&
             held.Token == "" && held.TargetId == "" && held.Verb == "", "unavailable term");
        Private(held);
        Retired(flow,old,6);
        Retired(flow,held,8);

        long t = 10;
        foreach (bool started in new[]{false,true})
        foreach (string mode in new[]{"change","remove","stop","inline"})
        {
            flow.SetGlossary(Book);
            var ticket = flow.Ask(shortAsk,Look(),t++);
            Preview(ticket,"s");
            if (started) Need(flow.Confirm(ticket,Look(),t++,Gate), "start before " + mode);
            if (mode == "stop" || mode == "inline")
            {
                var cancelled = flow.Ask(mode == "stop" ? stop : inlineStop,Look(),t++);
                Need(cancelled.Route == "cancel" && !cancelled.CanConfirm && cancelled.Token == "", "stop");
            }
            else
            {
                flow.SetGlossary(mode == "remove" ? null : incomplete);
                Need(flow.Current == null, "glossary invalidates current");
            }
            Retired(flow,ticket,t);
            t += 2;
            if (mode == "remove") Preview(flow.Ask(longAsk,Look(),t++),"s");
        }

        // Positive control: after cancellation, a newly visible *different* target works exactly once.
        var fresh = flow.Ask(longAsk,Look(true),t++);
        Preview(fresh,"r");
        int before = writes;
        Need(flow.Confirm(fresh,Look(true),t++,Gate), "fresh start");
        Need(flow.Settle(fresh,Look(true),t++,Gate,Apply), "fresh acknowledgement");
        Need(!flow.Settle(fresh,Look(true),t,Gate,Apply) && writes == before+1, "exactly one write");
    }

    static void Main()
    {
        Vocabulary();
        var model = new SpeechHead(File.ReadAllBytes("speech.bin"));
        Exercise(model,"Label the spool!","LABEL THE SPOOL RACK！","I take that back.",
                 "Please label the spool rack, stop!");
        Exercise(model,"给线轴贴签。","请给线轴架贴签！","取消！","帮我把线轴架贴签，算了！");
        Console.WriteLine($"GLOSSARY {checks} {writes}");
    }
}
