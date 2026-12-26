using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using LSM.GameAI;
using Actor = LSM.GameAI.GesturePerformance;
using Frame = LSM.GameAI.GestureDirection.Frame;
using Ticket = LSM.GameAI.StoryAdvisor.Ticket;
using Map = System.Collections.Generic.Dictionary<string, int>;

static class CueChecks
{
    const string Lift = "index_raise", Nod = "small_nod";
    static readonly Map Hands = new Map { { Lift, 1 }, { Nod, 1000 } };
    static readonly string Profile = File.ReadAllText("studio.gch");
    static readonly StoryWorker Worker = new StoryWorker();

    static Actor Make(bool local = false, int gap = 0, bool allowRepeat = true) =>
        new Actor("port", "slot", "lin", new[] { Nod, Lift }, new[] { "explain/clear" }, Profile,
            allowRepeat, new[] { "alert" }, new Actor.Settings { LocalOnly = local, CooldownMs = gap });

    static Frame Line(int revision, string plot = "bell", bool speaking = true, string who = "lin",
        bool allowed = true) => new Frame(who, "lock", plot, "explain", "clear", revision, allowed, speaking);

    static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
    }

    static void Ready() => Check(SpinWait.SpinUntil(() => Worker.Ready, 3000), "worker still busy");

    static string Decide(string instructions, string prompt, int count, int budget, Func<bool> stop)
    {
        string expected = prompt.Contains("\"plot\":\"other_pose\"") ? Nod : Lift;
        if (count != 1 || budget <= 0 || instructions != StoryAdvisor.Instructions ||
            !prompt.Contains("\"choices\":[\"" + expected + "\"]")) return "";
        if (prompt.Contains("\"plot\":\"wait\"")) while (!stop()) Thread.Sleep(1);
        if (prompt.Contains("\"plot\":\"bell\"") && !prompt.Contains("\"id\":\"two_beats\"")) return "";
        if (prompt.Contains("\"plot\":\"again\"") &&
            !prompt.Contains("\"weeks_same_beat_tone_weight\":{\"none\":0,\"index_raise\":8}")) return "";
        if (prompt.Contains("\"plot\":\"bad\"")) return "{\"choice\":2}";
        return prompt.Contains("\"plot\":\"quiet\"") ? "{\"choice\":0}" : "{\"choice\":1}";
    }

    static float Tick(Actor actor, Ticket ticket, long ms, Frame frame, bool allowed = true, bool witness = false) =>
        actor.Tick(ticket, ms, frame, allowed, .89f, .55f, .14f, .42f, .85f, 1, witness);

    static void Settle(Actor actor, Ticket ticket, long ms, Frame frame, bool witness = false)
    {
        Check(ticket != null && SpinWait.SpinUntil(() =>
        {
            Tick(actor, ticket, ms, frame, true, witness);
            return actor.Status != "waiting";
        }, 3000), "no vote");
    }

    static void Gates()
    {
        var actor = Make();
        int rev = 0;
        void Skip(string cue, Map priority, string status, int ms = 4000)
        {
            var frame = Line(++rev);
            Check(actor.BeginCue(Worker, 0, frame, cue, priority, ms) == null && actor.Status == status &&
                actor.BeginCue(Worker, 0, frame, Lift, Hands, 4000) == null && actor.Candidate == "" &&
                actor.ReviewChoice == -1 && Worker.Ready, "skip or replay " + status);
        }
        foreach (string cue in new[] { null, "", "none", "still", "INDEX_RAISE", "unknown" })
            Skip(cue, Hands, "invalid");
        Skip(Lift, new Map { { Lift, 1 }, { "unknown", 2 } }, "invalid");
        Skip(Lift, new Map { { Nod, 1000 } }, "blocked");
        Skip(Lift, new Map { { Lift, 0 }, { Nod, 1000 } }, "blocked");
        Skip(Lift, new Map { { Lift, 1001 } }, "invalid");
        Skip(Lift, new Map(StringComparer.OrdinalIgnoreCase) { { "INDEX_RAISE", 9 } }, "invalid");
        Skip(Lift, Hands, "budget", 769);
        Check(actor.BeginCue(Worker, 0, Line(++rev, allowed: false), Lift, Hands, 4000) == null &&
            actor.Status == "guarded", "host disallowed");
        Check(actor.BeginCue(null, 0, Line(++rev), Lift, Hands, 4000) == null &&
            actor.Status == "unavailable", "missing reviewer");
        var local = Make(true);
        Check(local.BeginCue(Worker, 0, Line(1), Lift, Hands, 4000) == null && local.Status == "unavailable" &&
            local.Begin(null, 0, Line(1), Hands, 4000, scores: Hands) == null && Worker.Ready, "local fallback");
        Check(local.Begin(null, 0, Line(2), Hands, 4000, scores: Hands) != null &&
            local.Status == "prepared" && local.Candidate == Nod, "ordinary local behavior");
    }

    static void Observations()
    {
        var a = Make();
        Check(a.Witness(0, Line(0, "pier", false), "fog_lifts") && a.Status == "observed" &&
            a.Played.Length == 0 && a.Weight == 0 && Worker.Ready, "silent witness");
        Check(!a.Witness(9000, Line(0), "duplicate") && !a.Witness(9000, Line(1, who: "other"), "foreign") &&
            !a.Witness(1, Line(1, allowed: false), "forbidden") && !a.Witness(1, Line(1), "retry") &&
            !a.Witness(2, Line(2), "not a marker"), "invalid witness");
        string save = a.Capture(4, 17);
        Check(save.Contains("|fog_lifts") && !save.Contains("foreign") && !save.Contains("forbidden") &&
            !save.Contains("duplicate") && !save.Contains("retry"), "only observed");
        var b = Make();
        Check(b.Restore(save, 4, 17) && b.Capture(4, 17) == save, "observation round trip");
        var f = Line(4, "wait");
        var t = b.BeginCue(Worker, 2000, f, Lift, Hands, 3000);
        Check(t != null && t.Prompt.Contains("fog_lifts") && !b.Witness(9000, Line(3), "old") &&
            b.Status == "waiting", "stale witness");
        Check(b.Witness(2010, Line(5), "gull") && b.Status == "observed" && b.Candidate == "" &&
            Tick(b, t, 2011, f) == 0 && b.Played.Length == 0, "new witness revokes prior");
        Ready();
        Check(b.BeginCue(Worker, 2020, Line(5), Lift, Hands, 3000) == null, "retired witness");
        Check(b.Clear(2021) && !b.Capture(2021, 18).Contains("fog_lifts"), "forget witness");
        Check(!b.Witness(1, Line(7), "time") && !b.Ready, "witness clock reversal");
    }

    static void Interruptions()
    {
        var f = Line(3, "wait");
        var score = new Map { { Lift, 1000 } };
        for (int i = 0; i < 10; ++i)
        {
            Ready();
            var a = Make();
            var t = i == 0 ? a.Begin(Worker, 0, f, Hands, 1000, scores: score)
                           : a.BeginCue(Worker, 0, f, Lift, Hands, 1000);
            Check(t != null && a.Candidate == Lift && Worker.Busy && a.Status == "waiting", "submission");
            var b = Make();
            Check(b.BeginCue(Worker, 0, f, Lift, Hands, 1000) == null && b.Status == "unavailable", "busy");
            Check(a.BeginCue(Worker, 9000, Line(2), null, null, 0) == null &&
                a.BeginCue(Worker, 9000, Line(4, who: "other"), "", null, 0) == null &&
                a.Status == "waiting" && Worker.Busy, "stale onset");
            if (i != 0)
                Check(a.BeginCue(Worker, 9000, f, Lift, Hands, 4000) == null &&
                    a.Status == "waiting" && Worker.Busy, "duplicate");
            switch (i)
            {
                case 0: a.BeginCue(Worker, 1, f, Lift, Hands, 1000); break;
                case 1: a.Begin(Worker, 1, f, Hands, 1000, scores: score); break;
                case 2: a.BeginCue(Worker, 1, f, Nod, Hands, 1000); break;
                case 3: a.BeginCue(Worker, 1, f, null, Hands, 1000); break;
                case 4: a.BeginCue(Worker, 1, f, Lift, new Map { { Lift, 0 } }, 1000); break;
                case 5: a.BeginCue(Worker, 1, f, Lift, new Map { { Lift, 1 }, { "other", 1 } }, 1000); break;
                case 6: a.BeginCue(Worker, 1, Line(3, "new"), Lift, Hands, 1000); break;
                case 7: Tick(a, t, 1, f, false); break;
                case 8: Tick(a, t, 350, f); break;
                case 9: a.BeginCue(Worker, 1, Line(4), "bad", Hands, 1000); break;
            }
            Check(a.Status == (i == 8 ? "late" : i == 9 ? "invalid" : "interrupted") && !Worker.Busy &&
                a.Candidate == "" && a.Weight == 0 && a.Played.Length == 0 && !a.End(t) &&
                a.BeginCue(Worker, 1, f, Lift, Hands, 1000) == null, "retired " + i);
        }
        Ready();
    }

    static string Visible()
    {
        var a = Make();
        var f = Line(1, speaking: false);
        var t = a.BeginCue(Worker, 0, f, Lift, Hands, 4000, "two_beats");
        Settle(a, t, 0, f);
        Check(a.Status == "prepared" && a.ReviewChoice == 1 && a.Weight == 0 && a.Played.Length == 0,
            "no early movement");
        f = Line(1);
        Check(Tick(a, t, 0, f) == 0 && Tick(a, t, 80, f) > 0 && a.Gesture == Lift &&
            !a.ConfirmVisible(t, 79, f, true) && a.Played.Length == 0, "pose requires render");
        Check(a.ConfirmVisible(t, 80, f, true) && !a.ConfirmVisible(t, 80, f, true) &&
            a.Played.Length == 1 && a.Played[0] == Lift, "one visible receipt");
        string save = a.Capture(80, 4);
        Check(a.BeginCue(Worker, 80, f, Nod, Hands, 4000) == null && a.Status == "interrupted" &&
            a.Weight == 0 && a.Played.Length == 1, "stop visible pose");
        var b = Make(gap: 5000);
        Check(b.Restore(save, 0, 4) && b.BeginCue(Worker, 4999, f, Lift, Hands, 4000) == null &&
            b.Status == "cooldown", "restored cooldown");
        f = Line(2, "again");
        var strict = Make(allowRepeat: false);
        Check(strict.Restore(save, 0, 4) && strict.BeginCue(Worker, 2500, f, Lift, Hands, 4000) == null &&
            strict.Status == "cooldown" && Worker.Ready, "actor excludes the pose despite permission");
        t = b.BeginCue(Worker, 5000, f, Lift, Hands, 4000);
        Settle(b, t, 5000, f);
        Check(b.Gesture == Lift && Tick(b, t, 5080, f) > 0 && !b.ConfirmVisible(t, 5080, f, false) &&
            b.Status == "interrupted" && b.Played.Length == 1, "weekly context and revoked draw");
        var hidden = Make();
        f = Line(1, "other_pose");
        t = hidden.BeginCue(Worker, 0, f, Nod, new Map { { Lift, 1000 }, { Nod, 1 } }, 4000);
        Settle(hidden, t, 0, f);
        Check(hidden.Gesture == Nod && Tick(hidden, t, 80, f) > 0 && Tick(hidden, t, 1500, f) == 0 &&
            hidden.Status == "unseen" && hidden.Played.Length == 0, "first catalog pose, no draw");
        return save.Substring(save.Length - 64);
    }

    static void Main()
    {
        using (Worker)
        {
            Check(Worker.StartProvider(Decide), "startup");
            Ready();
            Gates();
            Observations();
            Interruptions();
            for (int i = 0; i < 3; ++i)
            {
                string plot = i == 0 ? "bad" : "quiet";
                var a = Make();
                var f = Line(1, plot);
                var t = a.BeginCue(Worker, 0, f, Lift, Hands, 4000);
                Settle(a, t, 0, f, i == 2);
                Check(a.Weight == 0 && a.Gesture == "" && (plot == "bad"
                    ? a.Status == "invalid" && a.ReviewChoice == -1 && a.Played.Length == 0
                    : a.Status == "still" && a.ReviewChoice == 0 &&
                      (i == 2 ? a.Played[0] == "none" : a.Played.Length == 0)), "veto");
            }
            Console.WriteLine("CUE PASS " + Visible());
        }
    }
}
