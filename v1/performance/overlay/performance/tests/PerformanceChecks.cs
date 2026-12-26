using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Threading;
using LSM.GameAI;
using Actor = LSM.GameAI.GesturePerformance;
using Frame = LSM.GameAI.GestureDirection.Frame;
using Ticket = LSM.GameAI.StoryAdvisor.Ticket;

static class PerformanceChecks
{
    const string Lift = "index_raise", Nod = "small_nod";
    const int Week = 604800000;
    static readonly string[] Catalog = { Nod, Lift }, Moments = { "explain/emphatic" };
    static readonly Dictionary<string, int> Hands = new Dictionary<string, int> { { Lift, 900 }, { Nod, 700 } };
    static readonly Dictionary<string, int> Score = new Dictionary<string, int> { { Lift, 850 } };
    static readonly string Profile = File.ReadAllText("ferry/studio.txt");
    static int _cases, _calls;

    static void Check(bool value, string label)
    {
        if (!value) throw new InvalidOperationException(label);
        ++_cases;
    }

    static Frame Line(int version, bool speaking = true, string plot = "lost_property",
        string speaker = "ling", bool allowed = true) =>
        new Frame(speaker, "shop", plot, "explain", "emphatic", version, allowed, speaking);

    static Actor Make(bool local = true, int gap = 0, int strength = 1000, int soften = 120,
        string speaker = "ling") =>
        new Actor("fen", "leaf", speaker, Catalog, Moments, Profile, true, new[] { "expressive" },
            new Actor.Settings { LocalOnly = local, CooldownMs = gap, Strength = strength, Soften = soften });

    static float Tick(Actor a, Ticket t, long ms, Frame f, bool allow = true, bool still = false) =>
        a.Tick(t, ms, f, allow, .89f, .55f, .14f, .42f, .85f, 1, still);

    static float First(Actor a, int version, long ms = 0)
    {
        var f = Line(version);
        var t = a.Begin(null, ms, f, Hands, 4000, scores: Score);
        Tick(a, t, ms, f);
        return Tick(a, t, ms + 80, f);
    }

    static string Local()
    {
        var f = Line(1);
        var a = Make();
        Check(a.Ready && a.Status == "idle" && !Make(true, 60001).Ready && !Make(true, 0, 0).Ready, "settings");
        var t = a.Begin(null, 0, f, Hands, 4000, "three_rings");
        Check(t != null && a.Status == "prepared" && a.ReviewChoice == -1 &&
            a.Candidate == Lift && a.Gesture == "", "local proposal");
        Check(Tick(a, t, 0, f) == 0 && !a.ConfirmVisible(t, 0, f, true), "zero is not visible");
        var trace = new List<int>();
        foreach (int ms in new[] { 40, 80, 150, 250, 420, 560, 1000 })
        {
            float weight = Tick(a, t, ms, f);
            trace.Add((int)Math.Round(weight * 1000000.0));
            if (ms != 80) continue;
            Check(a.Played.Length == 0 && weight > 0 && !a.ConfirmVisible(t, 79, f, true), "no implied receipt");
            Check(a.ConfirmVisible(t, 80, f, true) && !a.ConfirmVisible(t, 80, f, true), "single receipt");
            Check(a.Capture(81, 7) == "", "save on the sampled frame");
            var save = a.Capture(80, 7);
            Check(save.Contains("played|0|") && a.Played[0] == Lift, "record the visible pose");
            File.WriteAllText("saved.gchs", save);
        }
        Check(a.Weight == 0 && a.Status == "finished", "rest");
        _trace = string.Join(",", trace);
        var snapshot = File.ReadAllText("saved.gchs");
        Console.WriteLine("checkpoint=" + snapshot.Replace('\n', '^'));
        var original = new GestureRetention("fen", "leaf", "ling", Catalog, Moments, Profile, true);
        Check(original.Restore(snapshot, 12, 7) && original.Capture(12, 7) == snapshot, "legacy load");
        Check(a.Restore(original.Capture(12, 7), 0, 7) && a.Capture(0, 7) == snapshot, "legacy import");
        Check(a.Begin(null, 1799, f, Hands, 4000, scores: Score) == null && a.Status == "cooldown", "decision gap");
        var cool = Make(true, 5000);
        Check(cool.Restore(snapshot, 0, 7) && cool.Begin(null, 4900, f, Hands, 4000, scores: Score) == null
            && cool.Status == "cooldown", "extra gap survives reload");
        float lower = First(cool, 2, 5000);
        float regular = First(Make(), 2);
        Check(lower > 0 && lower < regular && lower > .85 * regular, "recent accent attenuation");
        Check(Math.Abs(First(Make(true, 0, 500), 2) * 2 - regular) < 1e-6, "strength");
        Check(Math.Abs(First(Make(), 1) - regular) > .0001, "revision changes accent");
        Check(cool.Restore(snapshot, 0, 7) && First(cool, 2, 60000) == regular, "full recovery");
        Check(cool.Restore(snapshot, 0, 7) && cool.Capture(8L * Week, 8) != "" && cool.Played.Length == 0, "eight weeks");
        Check(!cool.Restore(snapshot, 0, 8) && !cool.Ready && cool.Capture(0, 8) == "", "wrong checkpoint");
        Check(!cool.Restore(File.ReadAllText("invalid.gchs"), 0, 7), "resealed inconsistent save");
        Check(cool.Clear(12) && cool.Capture(11, 7) == "" && !cool.Ready && cool.Clear(1), "clock reversal");
        return snapshot;
    }

    static string _trace;
    static void ReserveAndReplays()
    {
        var a = Make();
        var preview = Line(2, false);
        var speaking = Line(2);
        var t = a.Begin(null, 0, preview, Hands, 1000);
        Check(t != null && Tick(a, t, 340, speaking) == 0 && a.Status == "playing", "on-time accent");
        float sample = Tick(a, t, 360, speaking);
        Check(sample > 0 && a.Status == "playing", "first visible sample inside pose reserve");
        Check(a.Begin(null, 0, preview, Hands, 1000) == null &&
            a.Begin(null, 0, Line(1, allowed: false), Hands, 1000) == null &&
            a.Begin(null, 5000, Line(3, speaker: "mei"), Hands, 1000) == null &&
            a.Ready && a.Weight == sample && a.Status == "playing", "stale onsets leave pose and clock intact");
        Check(a.ConfirmVisible(t, 360, speaking, true) && a.Played.Length == 1, "receipt inside reserve");
        Check(a.Begin(null, 361, Line(2, allowed: false), Hands, 1000) == null &&
            a.Weight == 0 && a.Status == "interrupted" && !a.End(t), "same revision revokes a visible pose");
        t = a.Begin(null, 2400, Line(3), Hands, 1000, scores: Score);
        Check(t != null && a.Begin(null, 2400, Line(3), new Dictionary<string, int> { { Nod, 700 } }, 1000)
            == null && a.Status == "interrupted" && !a.End(t), "same revision removes candidate permission");
        t = a.Begin(null, 3000, Line(4), Hands, 1000, scores: Score);
        Check(t != null && a.Begin(null, 3000, Line(4, true, "changed"), Hands, 1000) == null &&
            a.Status == "interrupted" && !a.End(t), "same revision changes context");
        t = a.Begin(null, 3600, Line(5), Hands, 1000, scores: Score);
        Tick(a, t, 3940, Line(5));
        Check(Tick(a, t, 4600, Line(5)) == 0 && a.Status == "late" && a.Played.Length == 1,
            "pose reserve never extends the actual line");
        t = a.Begin(null, 4800, Line(6), Hands, 4000, scores: Score);
        Tick(a, t, 4800, Line(6));
        Check(Tick(a, t, 6800, Line(6)) == 0 && a.Status == "late" && a.Played.Length == 1,
            "first receipt still expires after 2000 ms");
    }

    static void Gates()
    {
        var a = Make();
        var f = Line(1);
        var blocked = new Dictionary<string, int> { { Lift, 0 }, { Nod, 1000 } };
        var equal = new Dictionary<string, int> { { Lift, 650 }, { Nod, 650 } };
        Check(a.Begin(null, 0, f, blocked, 4000) == null && a.Status == "blocked", "hand occupied");
        Check(a.Begin(null, 1, Line(2), Hands, 769) == null && a.Status == "budget", "reserve");
        Check(a.Begin(null, 2, Line(3), Hands, 4000, scores: new Dictionary<string, int>()) == null &&
            a.Status == "no_candidate", "explicit abstention");
        Check(a.Begin(null, 3, Line(4), equal, 4000, scores: equal) == null && a.Status == "tie", "unresolved tie");
        f = Line(5);
        var t = a.Begin(null, 4, f, blocked, 4000, scores: equal);
        Check(t != null && a.Candidate == Nod, "host score alternative");
        Tick(a, t, 4, f);
        Check(Tick(a, t, 84, f) > 0 && !a.ConfirmVisible(t, 84, f, false)
            && a.Status == "interrupted" && a.Weight == 0 && a.Played.Length == 0, "revoked before render");
        Check(a.Begin(null, 650, f, Hands, 4000) == null, "once per revision");
        f = Line(6);
        t = a.Begin(null, 650, f, Hands, 4000);
        Tick(a, t, 650, f);
        Check(Tick(a, t, 730, f, false) == 0 && a.Status == "interrupted", "revoked during movement");
        f = Line(7);
        t = a.Begin(null, 1300, f, Hands, 4000);
        Tick(a, t, 1300, f);
        Check(Tick(a, t, 2800, f) == 0 && a.Status == "unseen" && a.Played.Length == 0, "hidden");
        f = Line(8);
        t = a.Begin(null, 3000, f, Hands, 4000);
        Check(Tick(a, t, 3020, Line(8, true, "other")) == 0 && a.Status == "interrupted", "context changed");
        var active = a.Begin(null, 3600, Line(9), Hands, 4000);
        Check(!a.End(t) && Tick(a, t, 5, f) == 0 && a.Ready && a.End(active), "stale callbacks");
        var b = Make(false);
        Check(b.Begin(null, 0, Line(1), Hands, 4000) == null && b.Status == "unavailable", "no fallback");
        var repeated = Make();
        for (int i = 0; i < 2; ++i)
        {
            f = Line(i + 1);
            long ms = i * 2500;
            var line = repeated.Begin(null, ms, f, Hands, 4000);
            Tick(repeated, line, ms, f);
            Check(Tick(repeated, line, ms + 80, f) > 0 && repeated.Gesture == Lift &&
                repeated.ConfirmVisible(line, ms + 80, f, true) && repeated.End(line), "confirmed repetition");
        }
        var continued = Make();
        Check(continued.Restore(repeated.Capture(5000, 2), 0, 2), "resume after two lifts");
        continued.Begin(null, 0, Line(3), Hands, 4000);
        Check(continued.Candidate != Lift && continued.Played.Length == 2, "GCH1 suppresses a third lift");
    }

    static string Decide(string instruction, string prompt, int count, int budget, Func<bool> stop)
    {
        Interlocked.Increment(ref _calls);
        if (count != 1 || budget < 1 || instruction != StoryAdvisor.Instructions ||
            !prompt.Contains("\"choices\":[\"index_raise\"]") || !prompt.Contains("\"traits\":[\"expressive\"]") ||
            prompt.Contains("leaf") || prompt.Contains("ling") || prompt.Contains("private")) return "";
        if (prompt.Contains("\"plot\":\"after_week\"") &&
            (!prompt.Contains("\"weeks_same_beat_tone_weight\":{\"none\":0,\"index_raise\":7}") ||
             !prompt.Contains("\"recent\":[]"))) return "";
        if (prompt.Contains("\"plot\":\"lost_property\"") && !prompt.Contains("\"id\":\"three_rings\"")) return "";
        if (prompt.Contains("\"plot\":\"malformed\"")) return "{\"choice\":1,\"grant\":true}";
        if (prompt.Contains("\"plot\":\"wait\""))
            while (!stop()) Thread.Sleep(1);
        return prompt.Contains("\"plot\":\"decline\"") ? "{\"choice\":0}" : "{\"choice\":1}";
    }

    static void WaitFor(Func<bool> done)
    {
        var timer = Stopwatch.StartNew();
        while (!done() && timer.ElapsedMilliseconds < 2500) Thread.Sleep(1);
        Check(done(), "worker timeout");
    }

    static void SharedJobs(StoryWorker worker, string snapshot)
    {
        var f = Line(1, true, "next", "mei");
        for (int i = 0; i < 3; ++i)
        {
            var waiting = Line(1, true, i == 2 ? "decline" : "wait");
            var a = Make(false);
            var b = Make(false, speaker: "mei");
            Check(!b.Restore(snapshot, 0, 7) && !b.Ready && b.Clear(0), "reject another actor's save");
            var old = a.Begin(worker, 0, waiting, Hands, 4000, scores: Score);
            Check(old != null && worker.Busy, "first borrower");
            // A host takeover can precede the old component's last callback.
            if (i == 2)
            {
                StoryWorker.Reply taken = null;
                WaitFor(() => (taken ??= worker.Poll()) != null);
                Check(taken.Wire == "{\"choice\":0}", "host collected the old veto");
            }
            else worker.Cancel();
            WaitFor(() => worker.Ready);
            var current = b.Begin(worker, 0, f, Hands, 4000, scores: Score);
            Check(current != null && worker.Busy, "new borrower");
            if (i == 0)
                Check(a.Restore(snapshot, 0, 7) && worker.Busy, "old restore cannot cancel new job");
            else
                Check(Tick(a, old, 1, waiting) == 0 && a.Status == "interrupted" &&
                    a.ReviewChoice == -1 && worker.Busy, "old poll cannot consume new reply");
            WaitFor(() => { Tick(b, current, 3340, f); return b.Status != "waiting"; });
            Check(b.Status == "playing" && b.ReviewChoice == 1 && Tick(b, current, 3360, f) > 0 &&
                b.ConfirmVisible(current, 3360, f, true) && b.Played.Length == 1 &&
                b.Played[0] == Lift && b.End(current), "new review owns the receipt inside reserve");
        }
    }

    static void ReloadAndRevoke(StoryWorker worker, string snapshot)
    {
        var a = Make(false);
        var f = Line(9, true, "wait");
        var old = a.Begin(worker, 0, f, Hands, 4000, scores: Score);
        Check(old != null && a.Restore(snapshot, 0, 7) && !worker.Busy, "release pending job on restore");
        WaitFor(() => worker.Ready);
        var next = Line(9, true, "next");
        var current = a.Begin(worker, 2000, next, Hands, 4000, scores: Score);
        Check(current != null && !a.End(old) && Tick(a, old, 0, f) == 0 &&
            a.Status == "waiting" && worker.Busy, "same revision after reload has a new ticket");
        WaitFor(() => { Tick(a, current, 2000, next); return a.Status != "waiting"; });
        Check(a.ReviewChoice == 1 && Tick(a, current, 2080, next) > 0 &&
            !a.ConfirmVisible(old, 2080, next, true) && a.ConfirmVisible(current, 2080, next, true) &&
            a.Played.Length == 2 && a.End(current), "only the new ticket can add a receipt");
        f = Line(10, true, "wait");
        current = a.Begin(worker, 4000, f, Hands, 4000, scores: Score);
        var blocked = new Dictionary<string, int> { { Lift, 0 }, { Nod, 700 } };
        Check(current != null && a.Begin(worker, 4000, f, blocked, 4000) == null &&
            !worker.Busy && a.Status == "interrupted" && !a.End(current), "zero priority cancels pending review");
        WaitFor(() => worker.Ready);
        Check(a.Begin(worker, 4600, f, Hands, 4000) == null && worker.Ready,
            "a revoked revision cannot submit again");
    }

    static void FrozenClock(StoryWorker worker)
    {
        // Two 120 ms start budgets. Only the background request has a wall-clock deadline.
        var local = Make();
        var remote = Make(false);
        var f = Line(1, true, "wait");
        var pose = local.Begin(null, 0, f, Hands, 770, scores: Score);
        var review = remote.Begin(worker, 0, f, Hands, 770, scores: Score);
        Check(pose != null && review != null, "minimum start budget");
        Thread.Sleep(170);
        Check(Tick(remote, review, 0, f) == 0 && remote.Status == "late" &&
            remote.ReviewChoice == -1 && !worker.Busy, "review wall timeout on a frozen clock");
        Check(Tick(local, pose, 0, f) == 0 && Tick(local, pose, 80, f) > 0 && local.End(pose),
            "a local pose follows simulation time");
    }

    static void Review(string snapshot)
    {
        using (var worker = new StoryWorker())
        {
            Check(worker.StartProvider(Decide), "launch");
            WaitFor(() => worker.Ready);
            var a = Make(false);
            var f = Line(1, false);
            var t = a.Begin(worker, 0, f, Hands, 4000, "three_rings", "private", new[] { "private" });
            Check(t != null && a.Status == "waiting", "one offer");
            Check(a.Begin(worker, 0, f, Hands, 4000, "three_rings", "private", new[] { "private" }) == null &&
                a.Begin(worker, 0, Line(0), Hands, 4000) == null &&
                a.Begin(worker, 0, Line(8, speaker: "mei"), Hands, 4000) == null &&
                a.Status == "waiting" && worker.Busy, "duplicate, older and foreign onsets while waiting");
            WaitFor(() => { Tick(a, t, 0, f); return a.Status != "waiting"; });
            for (int i = 0; i < 90; ++i) Tick(a, t, i, f);
            Check(_calls == 1 && a.Status == "prepared" && a.ReviewChoice == 1 && a.Gesture == "" && worker.Ready,
                "no poll submissions");
            var b = Make(false);
            var wait = Line(1, true, "wait");
            var busy = b.Begin(worker, 0, wait, Hands, 4000, scores: Score);
            Check(busy != null && worker.Busy, "shared reviewer borrowed");
            Check(Make(false).Begin(worker, 0, f, Hands, 4000) == null && worker.Busy, "busy no steal");
            f = Line(1);
            Check(Tick(a, t, 90, f) == 0 && Tick(a, t, 170, f) > 0 && a.Gesture == Lift &&
                a.ConfirmVisible(t, 170, f, true) && a.End(t) && worker.Busy, "mapped index and shared release");
            Check(b.Restore(snapshot, 0, 7) && !worker.Busy && Tick(b, busy, 100, wait) == 0, "reload cancels");
            WaitFor(() => worker.Ready);
            f = Line(1, true, "after_week");
            t = b.Begin(worker, Week, f, Hands, 4000, scores: Score);
            WaitFor(() => { Tick(b, t, Week, f); return b.Status != "waiting"; });
            Check(b.Gesture == Lift && b.End(t), "weekly context projection");
            for (int i = 0; i < 3; ++i)
            {
                string test = i == 2 ? "malformed" : "decline";
                var actor = Make(false);
                bool witness = i == 1;
                f = Line(1, true, test);
                t = actor.Begin(worker, 0, f, Hands, 4000, scores: Score);
                WaitFor(() => { Tick(actor, t, 0, f, true, witness); return actor.Status != "waiting"; });
                Check(actor.ReviewChoice == (i == 2 ? -1 : 0) && actor.Status == (test == "malformed" ? "invalid" : "still") &&
                    actor.Played.Length == (witness ? 1 : 0) && actor.Gesture == "" && actor.Weight == 0,
                    "only witnessed stillness enters memory");
                Check(witness ? actor.Played[0] == "none" : !actor.Capture(0, 9).Contains("none|"), "veto history");
            }
            var slow = Make(false);
            t = slow.Begin(worker, 0, wait, Hands, 1000, scores: Score);
            Check(t != null && Tick(slow, t, 350, wait) == 0 && slow.Status == "late" &&
                slow.Played.Length == 0 && !worker.Busy, "exact deadline");
            WaitFor(() => worker.Ready);
            SharedJobs(worker, snapshot);
            ReloadAndRevoke(worker, snapshot);
            FrozenClock(worker);
        }
    }

    static void Main()
    {
        string saved = Local();
        ReserveAndReplays();
        Gates();
        Review(saved);
#if TEST_FERRY
        FerryPerformanceChecks.Run(Profile);
#endif
        Console.WriteLine("PERFORMANCE PASS " + _cases + " " + _trace);
    }
}
