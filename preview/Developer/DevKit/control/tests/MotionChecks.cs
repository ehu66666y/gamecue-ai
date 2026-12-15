using System;
using System.IO;
using GameCueSamples;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

static class MotionChecks
{
    const string Walk = "Walk to the gate.";
    const string Chinese = "前往大门。";
    static SpeechHead model;
    static int checks;

    static void Need(bool ok, string name)
    {
        if (!ok) throw new InvalidOperationException(name);
        checks++;
    }

    sealed class Probe : Courier
    {
        public Action OnRead, OnMove, AfterWrite, OnHalt, OnVerify, OnGuard;
        public int GuardCount;
        public bool Deny, Jam, FailedBrake, BadReadback;
        public Func<bool> Previous;

        public override TurnContext Observe()
        {
            OnRead?.Invoke();
            return base.Observe();
        }

        public override bool Allowed(MotionPort.Goal goal)
        {
            if (++GuardCount == 2) OnGuard?.Invoke();
            return !Deny && base.Allowed(goal);
        }

        public override MotionPort.Progress Move(MotionPort.Goal goal, Func<bool> canWrite)
        {
            if (Previous != null && Previous()) throw new InvalidOperationException("stale write gate");
            Previous = canWrite;
            OnMove?.Invoke();
            if (Jam) return MotionPort.Progress.Failed;
            var result = base.Move(goal, canWrite);
            if (canWrite()) throw new InvalidOperationException("second grant");
            AfterWrite?.Invoke();
            return result;
        }

        public override bool Halt()
        {
            OnHalt?.Invoke();
            return base.Halt() && !FailedBrake;
        }

        public override bool Verify(MotionPort.Goal goal)
        {
            OnVerify?.Invoke();
            return base.Verify(goal) && !BadReadback;
        }
    }

    static MotionPort.Request Start(MotionPort port, long tick = 1)
    {
        var r = port.Begin(Walk, tick, tick + 60);
        Need(r != null && r.Phase == "preview" && r.View.TargetId == "gate" && r.View.Verb == "walk",
            "walk preview " + r?.View?.Route + " " + r?.Reason);
        Need(port.Confirm(r, tick) && r.Phase == "reserved", "reserve");
        return r;
    }

    static void Boundaries()
    {
        var world = new InteractionSession(1);
        var host = new Probe();
        var port = host.Connect(model, world);
        var old = port.Begin(Walk, 1, 20, true);
        var r = port.Begin(Chinese, 2, 20, true);
        Need(old.Phase == "cancelled" && r.Phase == "review", "new input " + r.Reason);
        Need(!port.Review(old, "walk", "gate", 2) && !port.Confirm(r, 2), "old response and early press");
        Need(port.Review(r, "walk", "gate", 2) && !port.Review(r, "walk", "gate", 2), "one agreement");
        Need(!port.Step(r, 3) && !port.Confirm(old, 3) && port.Confirm(r, 3), "exact preview");
        Need(!port.Step(r, 3) && !port.Confirm(r, 3) && host.Writes == 0, "confirm cannot move");
        Need(port.Step(r, 4) && !port.Step(r, 4) && !port.Finish(r, 4) && host.Cell == 1, "duplicate tick");
        Need(port.Step(r, 5) && port.Step(r, 6) && r.Phase == "arrived" && host.AutoDirection == 0, "arrival");
        Need(!port.Step(r, 7) && port.Finish(r, 7) && !port.Finish(r, 8), "one finish");
        Need(r.Phase == "verified" && r.StartedAt == 4 && r.Steps == 3 && host.Verifications == 1, "verified");
        host.Cell = 0;
        var next = Start(port, 8);
        Need(!port.Finish(r, 9) && !port.Step(r, 9) && port.Step(next, 9), "late completion leaves new move alive");
        port.TakeOver();
        host.Cell = -4;
        Need(port.Manual && port.Begin(Walk, 10, 30) == null && !port.Step(next, 11) && host.Cell == -4, "manual wins");
        Need(port.ReturnControl() && !port.Step(next, 12) && !host.Previous(), "release never resumes");
        var disagree = port.Begin(Walk, 13, 30, true);
        Need(!port.Review(disagree, "walk", "other", 14) && !port.Review(disagree, "walk", "gate", 15),
            "no retarget or retry");
        var slow = port.Begin(Walk, 16, 17, true);
        Need(!port.Review(slow, "walk", "gate", 17) && slow.Reason == "expired", "late review");
        var expiring = Start(port, 20);
        Need(port.Step(expiring, 21) && !port.Step(expiring, 50) && expiring.Reason == "expired", "reader TTL");
        Need(port.Begin(Walk, 49, 70) == null, "expiry advances shared clock");
        var rollback = Start(port, 51);
        Need(port.Step(rollback, 52) && !port.Step(rollback, 51) && !port.Step(rollback, 53), "clock rollback");
        foreach (var input in new[] { "", "Stop!", new string('x', 257), "No question today." })
        {
            host.Cell = 0;
            var pending = Start(port, 55);
            Need(port.Step(pending, 56), "moving before edit");
            var edit = port.Begin(input, 56, 80);
            Need(edit.Phase == "cancelled" && pending.Phase == "interrupted" && host.AutoDirection == 0,
                "all new input interrupts");
            world.Reset(world.Epoch + 1);
        }
    }

    static void Callbacks()
    {
        foreach (string name in new[] { "stop", "manual", "nested", "observe", "deny", "replace", "revision",
            "jam", "brake", "halt_reenter", "verify_stop", "unverified", "throw" })
        {
            var world = new InteractionSession(1);
            var host = new Probe();
            var port = host.Connect(model, world);
            var r = Start(port);
            Need(port.Step(r, 2) && host.Cell == 1, "first move");
            switch (name)
            {
                case "stop": host.OnMove = port.Stop; break;
                case "manual": host.OnMove = port.TakeOver; break;
                case "nested": host.OnMove = () => port.Begin(Walk, 3, 30); break;
                case "observe": host.OnRead = port.Stop; break;
                case "deny": host.OnMove = () => host.Deny = true; break;
                case "replace": host.OnMove = () => ++host.Generation; break;
                case "revision": host.Revision++; break;
                case "jam": host.Jam = true; break;
                case "throw": host.OnMove = () => throw new ApplicationException(); break;
                case "brake":
                    host.FailedBrake = true;
                    port.Stop();
                    Need(port.Faulted && !port.Recover() && port.Begin(Walk, 3, 20) == null, "brake latch");
                    host.FailedBrake = false;
                    Need(port.Recover() && !port.Step(r, 4) && r.Reason == "halt_unverified", "explicit recovery");
                    break;
                case "halt_reenter":
                    host.OnHalt = port.Stop;
                    Need(port.Begin(Walk, 3, 30) == null && host.Brakes == 1, "stop during supersession");
                    break;
                case "verify_stop":
                case "unverified":
                    Need(port.Step(r, 3) && port.Step(r, 4), "reach gate");
                    host.BadReadback = name == "unverified";
                    if (!host.BadReadback) host.OnVerify = port.Stop;
                    Need(!port.Finish(r, 5) && !port.Finish(r, 5) && host.Verifications == 1, "reject false success");
                    Need(r.Phase == (host.BadReadback ? "failed" : "interrupted"), "distinct outcome");
                    continue;
            }
            bool threw = false;
            try { Need(!port.Step(r, 3), "blocked step " + name); }
            catch (ApplicationException) { threw = true; }
            Need(threw == (name == "throw") && host.Cell == 1 && host.AutoDirection == 0 &&
                !port.Step(r, 4) && !port.Finish(r, 4) && !host.Previous(), "no drift " + name);
            if (name == "jam" || name == "throw") Need(r.Phase == "failed", "failure " + name);
            if (name == "deny" || name == "replace") Need(r.Phase == "interrupted", "revocation " + name);
            if (name == "manual") Need(port.Manual, "takeover latched");
        }
    }

    static void AtWrite()
    {
        var world = new InteractionSession(1);
        var host = new Probe();
        var port = host.Connect(model, world);
        var blocked = port.Begin(Walk, 1, 20);
        host.OnGuard = port.TakeOver;
        Need(!port.Confirm(blocked, 2) && port.Manual && blocked.Reason == "manual", "take over inside guard");
        Need(port.ReturnControl() && host.Writes == 0, "no guard write");
        var r = Start(port, 3);
        host.AfterWrite = () => ++host.Generation;
        Need(port.Step(r, 4) && host.Cell == 1 && r.Steps == 1 && r.Halted &&
            r.Phase == "interrupted" && !port.Step(r, 5), "post-write replacement");
        host.AfterWrite = null;
        var arrival = Start(port, 6);
        Need(port.Step(arrival, 7), "approach");
        host.FailedBrake = true;
        Need(port.Step(arrival, 8) && host.Cell == 3 && port.Faulted && arrival.Phase == "failed" &&
            arrival.Reason == "halt_unverified" && !port.Finish(arrival, 8), "arrival without a proven stop");
        host.FailedBrake = false;
        Need(port.Recover() && host.Verifications == 0, "repair leaves arrival dead");
        host.Cell = 0;
        var notify = Start(port, 9);
        host.AfterWrite = port.TakeOver;
        Need(port.Step(notify, 10) && notify.Phase == "interrupted" && notify.Reason == "manual" &&
            notify.StartedAt == 10 && notify.Steps == 1 && notify.Halted && host.AutoDirection == 0 &&
            host.Cell == 1 && !port.Step(notify, 11), "takeover reported immediately after the write");
    }

    static void Contention()
    {
        var world = new InteractionSession(1);
        var one = new Courier().Connect(model, world);
        var two = new Courier("other").Connect(model, world);
        var r = Start(one);
        Need(one.Step(r, 2), "held in motion");
        var competitor = two.Begin(Walk, 2, 30);
        Need(!two.Confirm(competitor, 2), "claim unavailable");
        one.Stop();
        Need(two.Confirm(two.Begin(Walk, 3, 30), 3), "claim returned");
        two.Stop();
    }

    static string Replay(string mode, string order)
    {
        var world = new InteractionSession(1);
        var host = new Courier();
        var port = host.Connect(model, world);
        bool cold = mode == "cold";
        var r = port.Begin(Walk, 1, 9, cold);
        if (!cold && (!port.Confirm(r, 1) || !port.Step(r, 2))) throw new InvalidOperationException("setup");
        int before = -1, moving = -1, residual = -1;
        for (int i = 0; i < order.Length; ++i)
        {
            int tick = i + (cold ? 2 : 3);
            switch (order[i])
            {
                case 'r': port.Review(r, "walk", "gate", tick); break;
                case 'c': port.Confirm(r, tick); break;
                case 'a': case 'b': case 's': port.Step(r, tick); break;
                case 'l': port.Review(r, "walk", "gate", tick); break;
                case 'f': port.Finish(r, tick); break;
                case 'x':
                    before = host.Writes;
                    moving = host.AutoDirection;
                    switch (mode)
                    {
                        case "cold": case "stop": port.Stop(); break;
                        case "takeover": port.TakeOver(); break;
                        case "input": port.Begin(Chinese, tick, 15); break;
                        case "hidden": host.Visible = false; port.Step(r, tick); break;
                        case "replaced": ++host.Generation; port.Step(r, tick); break;
                        case "reset": world.Reset(2); port.Step(r, tick); break;
                        case "revoked": host.Permitted = false; port.Step(r, tick); break;
                        case "deadline": port.Step(r, 9); break;
                        default: throw new ArgumentException(mode);
                    }
                    residual = host.AutoDirection;
                    break;
            }
        }
        for (int tick = 10; tick < 13; tick++)
        {
            port.Step(r, tick);
            host.Cell += host.AutoDirection;
        }
        string row = string.Join(" ", mode, order, r.Phase, r.StartedAt, r.Steps, before, host.Writes,
            host.Cell, moving, residual, host.Brakes, host.Verifications, r.Halted ? 1 : 0);
        port.Stop();
        return row;
    }

    public static void Main()
    {
        model = new SpeechHead(File.ReadAllBytes("speech.bin"));
        Boundaries();
        Callbacks();
        AtWrite();
        Contention();
        using (var output = new StreamWriter("traces.txt"))
            foreach (string line in File.ReadLines("orders.txt"))
            {
                string[] parts = line.Split(' ');
                output.WriteLine(Replay(parts[0], parts[1]));
            }
        Console.WriteLine("GAMECUE_MOTION checks=" + checks);
    }
}
