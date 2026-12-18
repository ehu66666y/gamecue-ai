using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Threading;
using LSM.GameAI;
using Frame = LSM.GameAI.GestureDirection.Frame;

// A measurement harness, not a frame callback. The polling loop sleeps only in this test.
static class HabitProbe
{
    static readonly string[] Gestures = { "raise_finger", "touch_cuff", "tilt_head" };
    static readonly string[] Moments = { "corrects_record/firm", "notices_child/quiet",
        "explains_plan/calm", "enters_library/quiet", "warns_crowd/urgent" };

    static void Require(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
    }

    static string[] traits;
    static GestureDirection Actor() =>
        new GestureDirection("coast", "saveA", "curator", Gestures, Moments, true, traits);

    static Frame Line(int i, bool speaking = false)
    {
        var fields = Moments[i % Moments.Length].Split('/');
        return new Frame("curator", "museum", "map_found", fields[0], fields[1], i, true, speaking);
    }

    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        traits = args[2] == "habit" ? new[] { "expressive", "raises_finger_to_explain" } : Array.Empty<string>();
        var rows = new List<string>();
        using (var worker = new StoryWorker())
        {
            var timer = Stopwatch.StartNew();
            Require(worker.Start(args[0], args[1]), "local start");
            while (!worker.Ready && worker.Error == "" && timer.ElapsedMilliseconds < 45000) Thread.Sleep(2);
            Require(worker.Ready, "load");
            rows.Add("load\t" + timer.ElapsedMilliseconds);
            var actor = Actor();
            var played = new List<string>();
            var allowed = new Dictionary<string,int>{{ Gestures[0], 5 },{ Gestures[1], 5 }};
            for (int n = 0; n < 7; ++n)
            {
                // The highest local score belongs to a forbidden pose.
                var scores = new Dictionary<string,int>{{ Gestures[0], 600 },
                    { Gestures[1], n == 3 ? 700 : 500 },{ Gestures[2], 1000 }};
                var plan = GestureTendency.Choose(Gestures, scores, allowed, played.ToArray(), 6000, 500, 300);
                Require(plan.Candidate == Gestures[n == 3 ? 1 : 0], "permission");
                long at = n * 30000;
                timer.Restart();
                var ticket = plan.Begin(actor, worker, at, Line(n));
                Require(ticket != null, "ticket");
                while (actor.Status == "waiting" && timer.ElapsedMilliseconds < plan.TtlMs)
                {
                    actor.Tick(ticket, at + timer.ElapsedMilliseconds, Line(n), .7f,.4f,.2f,.6f,.8f);
                    if (actor.Status == "waiting") Thread.Sleep(1);
                }
                Require(actor.Status == "prepared", "no timely reply: " + actor.Status);
                long ms = timer.ElapsedMilliseconds;
                long now = at + ms;
                if (n == 6)
                {
                    string before = actor.ExportMemory();
                    Require(actor.Tick(ticket, now, Line(n + 1, true), .7f,.4f,.2f,.6f,.8f) == 0 &&
                        !actor.ConfirmVisible(ticket, now, Line(n,true)) && before == actor.ExportMemory(), "stale");
                    rows.Add(plan.Candidate + "\tinterrupted\t" + ms + "\t0");
                    break;
                }
                actor.Tick(ticket, now, Line(n,true), .7f,.4f,.2f,.6f,.8f,1,true);
                int peak = 0;
                if (actor.Status == "playing")
                {
                    Require(actor.Gesture == plan.Candidate, "wrong pose");
                    for (int dt = 16; dt <= 256; dt += 16)
                    {
                        var pose = actor.Tick(ticket, now + dt, Line(n,true), .7f,.4f,.2f,.6f,.8f);
                        Require(pose >= 0 && pose <= 1, "pose range");
                        peak = Math.Max(peak, (int)Math.Round(pose * 10000));
                        if (pose > 0 && actor.Status == "playing")
                            Require(actor.ConfirmVisible(ticket, now + dt, Line(n,true)), "synthetic receipt");
                    }
                    Require(peak > 0, "empty gesture");
                }
                else Require(actor.Status == "still", "invalid answer");
                played.Add(peak > 0 ? plan.Candidate : "none");
                rows.Add(plan.Candidate + "\t" + played[n] + "\t" + ms + "\t" + peak);
                if (n == 3)
                {
                    string recent = actor.ExportMemory(), trends = actor.ExportTrends();
                    actor = Actor();
                    Require(actor.ImportMemory(recent, trends, now + 500), "reload");
                    Require(actor.ExportMemory() == recent && actor.ExportTrends() == trends, "changed memory");
                }
            }
        }
        File.WriteAllLines("probe.tsv", rows);
        Console.WriteLine("HABIT_PROBE_OK");
    }
}
