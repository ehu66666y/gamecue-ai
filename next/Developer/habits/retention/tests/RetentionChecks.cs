using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using LSM.GameAI;
using Frame = LSM.GameAI.GestureDirection.Frame;

static class RetentionChecks
{
    static readonly Frame F = new Frame("keeper", "hall", "harbor", "grant", "soft", 3, true, true);
    static readonly string Profile = File.ReadAllText("profile.gch");
    static string _reply;

    static GestureRetention Actor(bool weeks = true) => new GestureRetention("fen", "leaf", "keeper",
        new[] { "nod", "flash" }, weeks ? new[] { "grant/soft" } : Array.Empty<string>(), Profile, true);

    static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
    }

    static void Emit(string tag, string snapshot) => Console.WriteLine(tag + "=" + snapshot.Replace("\n", "^"));

    static void HistoryChecks()
    {
        int good = 0, bad = 0;
        foreach (string line in File.ReadAllLines("history.tsv"))
        {
            var fields = line.Split('\t');
            bool valid = fields[1] == "1";
            string[] moments = fields[2] == "" ? Array.Empty<string>() : fields[2].Split(',');
            var a = new GestureRetention("fen", "leaf", "keeper", new[] { "nod", "flash" }, moments, Profile, true);
            if (moments.Length > 0) moments[0] = "changed/soft";
            string text = fields[3].Replace("^", "\n");
            Check(a.Ready && a.Restore(text, 17, 27) == valid && a.Ready == valid &&
                a.Capture(17, 27) == (valid ? text : ""), "history: " + fields[0]);
            if (valid) ++good; else ++bad;
        }
        Console.WriteLine("history=" + good + "/" + bad);
    }

    static float Tick(GestureRetention a, StoryAdvisor.Ticket t, long now, bool still = false) =>
        a.Tick(t, now, F, .8f, .4f, .1f, .6f, .7f, witnessedStill: still);

    static StoryAdvisor.Ticket Act(GestureRetention a, StoryWorker w, long now, string id,
        bool witness = true)
    {
        _reply = id == "none" ? "{\"choice\":0}" : "{\"choice\":1}";
        var t = a.Begin(w, now, F);
        Check(t != null && !a.ConfirmVisible(t, now, F), "start");
        var timer = Stopwatch.StartNew();
        while (a.Status == "waiting" && timer.ElapsedMilliseconds < 3000)
        {
            Tick(a, t, now, id == "none" && witness);
            Thread.Sleep(1);
        }
        if (id == "none")
        {
            Check(a.Status == "still" && Tick(a, t, now, true) == 0, "still");
            return t;
        }
        Check(a.Gesture == id && Tick(a, t, now + 80) > 0, "actual proposal " + id);
        Check(!a.ConfirmVisible(t, now + 81, F), "wrong time");
        if (witness)
            Check(a.ConfirmVisible(t, now + 80, F) && !a.ConfirmVisible(t, now + 80, F), "visible once");
        return t;
    }

    static void Main()
    {
        HistoryChecks();
        using var w = new StoryWorker();
        Check(w.StartProvider((ins, prompt, n, ms, stop) => n == 1 ? _reply : "invalid")
            && SpinWait.SpinUntil(() => w.Ready, 3000), "provider");
        var quiet = Actor();
        var idle = new Frame("keeper", "hall", "harbor", "nothing", "soft", 2, true, true);
        Check(quiet.Begin(w, 0, idle) == null && quiet.Status == "no_candidate" && w.Ready,
            "a local abstention must not ask the worker");
        var cue = Act(quiet, w, 100, "nod");
        Check(quiet.End(cue), "first request after abstention");

        var a = Actor();
        var first = Act(a, w, 0, "nod");
        var saved = a.Capture(80, 27);
        Emit("first", saved);
        a.Played[0] = "tampered";
        Check(a.Played[0] == "nod" && a.Capture(81, 27) == "" && a.End(first), "copy, tick, end");

        var b = Actor();
        Check(b.Restore(saved, 100, 27) && b.Capture(100, 27) == saved &&
            b.Begin(w, 100, F) == null, "reload and cooldown");
        var next = Act(b, w, 2000, "flash", false);
        Check(!b.ConfirmVisible(first, 2080, F) && !b.End(first) &&
            b.ConfirmVisible(next, 2080, F), "foreign callback");
        Emit("next", b.Capture(2080, 28));
        Check(!b.Restore(saved, 2080, 28) && !b.Ready &&
            !b.ConfirmVisible(next, 2080, F) && b.Restore(saved, 0, 27), "checkpoint retry");

        var missed = Act(b, w, 2000, "flash", false);
        Check(b.End(missed) && !b.ConfirmVisible(missed, 2080, F) && b.Played.Length == 1, "unseen");
        var zero = Act(b, w, 4000, "none", false);
        Check(b.Played.Length == 1 && Tick(b, zero, 4000, true) == 0, "unwitnessed");
        Act(b, w, 6000, "none");
        Emit("quiet", b.Capture(6000, 29));
        Check(b.Played.Length == 2 && b.Played[1] == "none", "witnessed once");

        var queued = b.Begin(w, 8000, F);
        Check(queued != null && b.Restore(saved, 0, 27) && Tick(b, queued, 8000, true) == 0 &&
            b.Capture(0, 27) == saved && SpinWait.SpinUntil(() => w.Ready, 3000), "cancel on reload");
        var pending = Act(b, w, 8000, "flash", false);
        int i = 0;
        foreach (string line in File.ReadAllLines("bad.txt"))
        {
            Check(!b.Restore(line.Replace("^", "\n"), 8080, 27) && !b.Ready &&
                !b.ConfirmVisible(pending, 8080, F) && b.Capture(8080, 27) == "" &&
                b.Begin(w, 8080, F) == null && b.Restore(saved, 0, 27) &&
                b.Capture(0, 27) == saved, "malformed case " + i++);
        }
        Console.WriteLine("bad=" + i);
        Emit("week", b.Capture(604800000, 27));
        Check(b.Played.Length == 1 && b.Restore(b.Capture(604800000, 27), 0, 27), "week reload");
        string boundary = b.Capture(7L * 604800000 - 1, 27);
        Check(b.Restore(boundary, 17, 27) && b.Played.Length == 1, "64-bit age");
        Emit("expired", b.Capture(18, 27));
        Check(b.Played.Length == 0 && b.Capture(0, 27) == "" && !b.Ready && b.Clear(0), "rollback");
        var late = Act(b, w, 0, "nod", false);
        Check(Tick(b, late, 2000) == 0 && !b.ConfirmVisible(late, 2000, F) &&
            b.Status == "late" && b.Played.Length == 0, "receipt deadline");

        var c = Actor(false);
        for (int j = 0; j < 66; ++j) Act(c, w, j * 3000, j % 2 == 0 ? "nod" : "flash");
        string ring = c.Capture(195080, 30);
        Check(c.Played.Length == 64 && c.Restore(ring, 0, 30) &&
            c.Capture(0, 30) == ring && !b.Restore(ring, 0, 30), "ring, no trends");
        Emit("ring", ring);
    }
}
