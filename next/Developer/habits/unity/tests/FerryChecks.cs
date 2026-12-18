using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using GameCueSamples;
using LSM.GameAI;
using UnityEngine;
using Frame = LSM.GameAI.GestureDirection.Frame;

static class FerryChecks
{
    static int _checks;
    static string _profile;
    static readonly FerryDelivery Warm = new FerryDelivery(.52f, .46f, .12f, .78f, .55f);
    static readonly FerryDelivery Firm = new FerryDelivery(.9f, .41f, .14f, .44f, .78f);
    static Frame Thanks(int revision = 1, bool speaking = true, bool allowed = true) =>
        new Frame("guide", "ferry_deck", "crossing", "thanks_the_cloud_ferryman", "grateful",
            revision, allowed, speaking);
    static readonly Frame Rule = new Frame("guide", "ferry_deck", "crossing",
        "explains_the_mooring_rule", "clear", 2, true, true);
    static readonly Frame Listen = new Frame("guide", "ferry_deck", "crossing",
        "listens_for_the_tide_bell", "intent", 3, true, true);
    static FerryMotion Actor(string slot = "pier") => new FerryMotion("cloud_river", slot, "guide", _profile, true);

    static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
        ++_checks;
    }

    static void Resolve(FerryMotion actor, long now, string status)
    {
        var timer = Stopwatch.StartNew();
        while (actor.Status == "waiting" && timer.ElapsedMilliseconds < 2500)
        {
            actor.Tick(now, 10);
            Thread.Sleep(1);
        }
        Check(actor.Status == status && actor.Weight == 0, "expected " + status + ", got " + actor.Status);
    }

    static void Bones()
    {
        var q = new Quaternion(0, .5f, 0, .8660254f);
        var x = new Vector3(3, 0, 0);
        var z = new Vector3(0, 0, 1);
        Check(FerryRotation.TryPose(q, x, 7, .5f, out var nod) &&
            Math.Abs(Quaternion.Dot(q, nod) - Math.Cos(1.75 * Math.PI / 180)) < .00001 &&
            nod.x > 0 && nod.z < 0, "local axis, normalized, half weight");
        Check(FerryRotation.TryPose(q, z, -19, 1, out var lift) && lift.z < 0 && lift.x < 0,
            "signed finger lift");
        Check(!FerryRotation.TryPose(q, default, 10, 1, out _) &&
            !FerryRotation.TryPose(q, x, 31, 1, out _) &&
            !FerryRotation.TryPose(q, z, float.NaN, 1, out _) &&
            !FerryRotation.TryPose(q, x, 10, 0, out _) &&
            !FerryRotation.TryPose(q, x, 10, float.NaN, out _) &&
            !FerryRotation.TryPose(default, x, 7, 1, out _), "invalid joint inputs");
        var rotation = new FerryRotation();
        rotation.Record(q, nod);
        Check(rotation.Contributes(nod) && rotation.Release(nod, out var basePose) && basePose.Equals(q) &&
            !rotation.Release(nod, out _) && !rotation.Contributes(nod), "undo own pose exactly once");
        rotation.Record(q, nod);
        var other = nod;
        other.x += .000001f;
        Check(!rotation.Contributes(other) && !rotation.Release(other, out var kept) && kept.Equals(other),
            "do not replace an IK adjustment");
        rotation.Record(q, q);
        Check(!rotation.Contributes(q), "unchanged transform");
    }

    static void Cues()
    {
        var advice = new FerryRehearsal();
        using var worker = new StoryWorker();
        Check(worker.StartProvider(advice.Decide) && SpinWait.SpinUntil(() => worker.Ready, 2500), "ready");
        var actor = Actor();
        Check(actor.Ready && !new FerryMotion("w", "s", "guide", "damaged", true).Ready, "profile");
        Check(actor.Begin(worker, 0, Listen, Warm) == null && actor.Status == "no_candidate" && worker.Ready,
            "local skip");
        var first = actor.Begin(worker, 100, Thanks(speaking: false), Warm);
        Check(first != null, "prepare after abstention");
        Resolve(actor, 100, "prepared");
        Check(actor.Tick(400, 11) == 0 && actor.Played.Length == 0 && actor.UpdateLine(first, Thanks()),
            "silent before speech");
        Check(actor.Tick(600, 12) == 0 && actor.Gesture == FerryMotion.Nod &&
            actor.Tick(700, 13) > 0 && actor.Played.Length == 0, "nod begins on speech");
        Check(!actor.ConfirmVisible(first, 12, true) && !actor.ConfirmVisible(first, 13, false) &&
            actor.ConfirmVisible(first, 13, true) && !actor.ConfirmVisible(first, 13, true), "receipt gate");
        string saved = actor.Capture(730, 17);
        Check(saved.StartsWith("GCHS1|17|") && saved.Contains("~0:small_nod~"), "active capture on sample time");
        Check(actor.Tick(2200, 14) == 0 && actor.Status == "finished" && actor.Line == null, "finish");
        Check(!Actor("other").Restore(saved, 0, 17), "wrong save slot");
        Check(!actor.Restore(saved, 0, 18) && !actor.Ready && actor.Capture(1, 18) == "", "stale revision");
        Check(actor.Restore(saved, 0, 17) && actor.Played.Length == 1 && actor.Played[0] == FerryMotion.Nod &&
            actor.Capture(0, 17) == saved && actor.Begin(worker, 1, Thanks(), Warm) == null, "rebase and cooldown");
        var second = actor.Begin(worker, 2000, Thanks(), Warm);
        Resolve(actor, 2000, "playing");
        Check(second != null && actor.Tick(2100, 15) > 0 && !actor.UpdateLine(first, Thanks(8)) &&
            !actor.ConfirmVisible(first, 15, true) && actor.ConfirmVisible(second, 15, true), "stale callback");
        Check(actor.Begin(worker, 4000, Thanks(), Warm) == null && actor.Status == "no_candidate" &&
            actor.Played.Length == 2 && worker.Ready, "repeat cap after reload");
        var finger = actor.Begin(worker, 4100, Rule, Firm);
        Resolve(actor, 4100, "playing");
        Check(finger != null && actor.Gesture == FerryMotion.Finger && actor.Tick(4200, 16) > 0,
            "index lift");
        Check(!actor.UpdateLine(finger, new Frame("guide", Rule.Scene, Rule.Plot, Rule.Beat, Rule.Tone,
            3, true, true)) && actor.Weight == 0 && !actor.ConfirmVisible(finger, 16, true) &&
            actor.Played.Length == 2, "revision between sample and draw");
        advice.Veto = true;
        Check(actor.Begin(worker, 6100, Rule, Firm) != null, "ask before veto");
        Resolve(actor, 6100, "still");
        Check(actor.Line == null && actor.Gesture == "" && actor.Played.Length == 2, "unwitnessed veto");
        advice.Veto = false;
        var unseen = actor.Begin(worker, 8500, Rule, Firm);
        Resolve(actor, 8500, "playing");
        Check(actor.Tick(8600, 17) > 0 && actor.Tick(10100, 18) == 0 && actor.Status == "unseen" &&
            !actor.ConfirmVisible(unseen, 18, true) && actor.Played.Length == 2, "never drawn");
        Check(actor.Begin(worker, 11000, Rule, default) == null && worker.Ready, "reject invalid delivery");
        var open = actor.Begin(worker, 11100, Rule, Firm);
        Check(open != null && actor.Restore(saved, 0, 17) && actor.Line == null &&
            !actor.ConfirmVisible(open, 19, true) && SpinWait.SpinUntil(() => worker.Ready, 2500),
            "load cancels old line");
    }

    static void ShapeAndGuards()
    {
        using var worker = new StoryWorker();
        Check(worker.StartProvider(new FerryRehearsal().Decide) &&
            SpinWait.SpinUntil(() => worker.Ready, 2500), "shape provider");
        var warm = Actor();
        var firm = Actor();
        Check(warm.Begin(worker, 0, Thanks(), Warm) != null, "warm delivery");
        Resolve(warm, 0, "playing");
        Check(firm.Begin(worker, 0, Thanks(), Firm) != null, "firm delivery");
        Resolve(firm, 0, "playing");
        Check(warm.Gesture == firm.Gesture && warm.Gesture == FerryMotion.Nod &&
            Math.Abs(warm.Tick(100, 20) - firm.Tick(100, 20)) > .001f, "delivery shapes the same pose");
        var old = firm.Line;
        Check(firm.Begin(worker, 200, Listen, Warm) == null && firm.Weight == 0 &&
            !firm.ConfirmVisible(old, 20, true) && firm.Played.Length == 0, "quiet replacement clears pose");
        Check(warm.Tick(90, 21) == 0 && warm.Line == null && !warm.Ready, "clock rollback blocks");
        var expired = Actor();
        Check(expired.Begin(worker, 0, Thanks(speaking: false), Firm) != null, "preview");
        Resolve(expired, 0, "prepared");
        Check(expired.Tick(3501, 30) == 0 && expired.Line == null && expired.Status == "late" &&
            expired.Played.Length == 0, "preview timeout");
        var unseen = Actor();
        Check(unseen.Begin(worker, 0, Thanks(), Warm) != null, "unseen line");
        Resolve(unseen, 0, "playing");
        Check(unseen.Tick(2001, 31) == 0 && unseen.Status == "late" && unseen.Played.Length == 0,
            "unconfirmed receipt deadline");
    }

    static void Cancellation()
    {
        using var entered = new ManualResetEventSlim();
        using var canceled = new ManualResetEventSlim();
        using var worker = new StoryWorker();
        Check(worker.StartProvider((instructions, prompt, count, ms, stop) =>
        {
            entered.Set();
            if (SpinWait.SpinUntil(stop, 2400)) canceled.Set();
            return "{\"choice\":1}";
        }) && SpinWait.SpinUntil(() => worker.Ready, 2500), "delayed provider");
        var actor = Actor();
        var first = actor.Begin(worker, 0, Thanks(), Warm);
        Check(first != null && entered.Wait(2400) && !actor.UpdateLine(first, Thanks(2)) &&
            canceled.Wait(2400) && SpinWait.SpinUntil(() => worker.Ready, 2500) &&
            actor.Tick(100, 3) == 0 && actor.Played.Length == 0, "pending revision stops background job");
        var next = actor.Begin(worker, 2000, Thanks(), Warm);
        Check(next != null && !actor.UpdateLine(next, Thanks(allowed: false)) && actor.Line == null &&
            SpinWait.SpinUntil(() => worker.Ready, 2500), "permission revoked");
        var last = actor.Begin(worker, 4000, Thanks(), Warm);
        Check(last != null && !actor.UpdateLine(last, Thanks(speaking: false)) && actor.Line == null,
            "end speech");
    }

    static void Main(string[] args)
    {
        _profile = File.ReadAllText(args[0]);
        Bones();
        Cues();
        ShapeAndGuards();
        Cancellation();
        Console.WriteLine("FERRY PASS " + _checks + " managed checks. Fake provider. No Play Mode or camera.");
    }
}
