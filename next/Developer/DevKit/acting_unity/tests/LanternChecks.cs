using System;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using GameCueSamples;
using LSM.GameAI;
using CameraType = UnityEngine.CameraType;
using Rect = UnityEngine.Rect;

using Beat = LSM.GameAI.LanternDirector.Beat;
using Phase = LSM.GameAI.LanternDirector.Phase;

static class LanternChecks
{
    const string Yes = "{\"choice\":1}";
    const string No = "{\"choice\":0}";
    const string Header = "GCM1|lantern_lane|counter|ling";
    const string Divider = "\n~trends~\n";
    const long Week = 604800000L;
    static readonly Stopwatch Wall = Stopwatch.StartNew();
    static int _checks;

    static LanternDirector NewActor() =>
        new LanternDirector("lantern_lane", "counter", "ling", new[] { "expressive" });

    static LanternDirector CastMember(string slot, string actor = "ling") =>
        new LanternDirector("lantern_lane", slot, actor, new[] { "expressive" });

    static LanternSlot Slot(string save = "counter", string actor = "ling", bool weekly = true) =>
        new LanternSlot("lantern_lane", save, actor, new[] { "expressive" }, 17, weekly);

    static string Envelope(string version, string payload)
    {
        using var hash = SHA256.Create();
        var bytes = hash.ComputeHash(Encoding.UTF8.GetBytes(payload));
        var digest = new StringBuilder();
        foreach (byte b in bytes) digest.Append(b.ToString("x2"));
        return version + " " + digest + "\n" + payload;
    }

    static void Check(bool ok, string message)
    {
        if (!ok) throw new Exception(message);
        ++_checks;
    }

    static void Wait(Func<bool> done, string reason, int timeout = 4500)
    {
        long end = Wall.ElapsedMilliseconds + timeout;
        while (!done() && Wall.ElapsedMilliseconds < end) Thread.Sleep(1);
        Check(done(), reason);
    }

    static void Ready(StoryWorker worker)
    {
        Wait(() => worker.Ready || worker.Error.Length != 0, "startup timeout", 18000);
        Check(worker.Ready, "startup error " + worker.Error);
    }

    // Hold the virtual game clock before the accent while the real worker runs on wall time.
    static int Poll(LanternDirector actor, long start)
    {
        int count = 0;
        long limit = Wall.ElapsedMilliseconds + 4200;
        while (actor.Status == Phase.Waiting && Wall.ElapsedMilliseconds < limit)
        {
            actor.Tick(start, true);
            ++count;
            if (actor.Status == Phase.Waiting) Thread.Sleep(1);
        }
        Check(actor.Status != Phase.Waiting && actor.Weight == 0, "poll failed or premature motion");
        return count;
    }

    static void Blend()
    {
        var channel = new LanternBlend();
        Check(!channel.TryRestore(20, out float v) && v == 20, "idle write");
        Check(channel.Unchanged(20, 20) && !channel.Unchanged(20, 21) &&
            !channel.Unchanged(100, 100) && !channel.Unchanged(float.NaN, float.NaN), "still shape validation");
        Check(channel.TryApply(20, .5f, out v) && v == 60 && channel.Contributes(60), "neutral offset");
        Check(!channel.Unchanged(60, 60), "owned lift counted as stillness");
        Check(channel.TryApply(v, .25f, out v) && v == 40, "accumulating offset");
        Check(channel.TryRestore(v, out v) && v == 20 && !channel.Owned, "neutral restore");
        Check(channel.TryApply(12, .5f, out v) && !channel.TryRestore(28, out v) && v == 28, "external pose lost");
        Check(channel.TryApply(0, .02f, out v) && !channel.Contributes(v), "subthreshold receipt");
        Check(!channel.TryApply(72, .8f, out v) && v == 72 && !channel.Owned, "writer conflict");
        Check(!channel.TryApply(100, .8f, out v) && !channel.TryApply(float.NaN, 1, out v), "bad base");
    }

    static void PlayerViewChecks()
    {
        int start = _checks;
        const int player = 31, auxiliary = 42;
        bool View(int drawing = player, int selected = player, CameraType kind = CameraType.Game,
                  bool active = true, bool texture = false, int display = 0, int mask = -1, Rect? pixels = null) =>
            LanternView.Accepts(selected, drawing, kind, active, texture, display, mask, 7,
                pixels ?? new Rect(0, 0, 1280, 720), 1280, 720);

        Check(View(player, player) && View(auxiliary, auxiliary) && View(pixels: new Rect(640, 0, 640, 720)),
            "player view, assigned player or on-screen split view rejected");
        Check(!View(selected: 0) && !View(auxiliary), "missing or different player view");
        Check(!View(texture: true) && !View(display: 1), "texture or secondary display witnessed a beat");
        Check(!View(kind: CameraType.Reflection) && !View(kind: CameraType.SceneView) &&
              !View(kind: CameraType.Preview), "non-player camera credited");
        Check(!View(active: false) && !View(mask: ~(1 << 7)), "disabled camera or hidden layer");
        Check(!View(pixels: new Rect(1280, 0, 20, 20)) && !View(pixels: new Rect(0, -1, 20, 20)) &&
              !View(pixels: new Rect(0, 0, 20, 0)) && !View(pixels: new Rect(0, 0, float.NaN, 20)),
              "off-display or empty viewport");
        Check(!LanternView.Pending(false, 1, 4, 5, Phase.Lifting) &&
              !LanternView.Pending(false, 0, 5, 5, Phase.AwaitingStill) &&
              !LanternView.Pending(false, 1, 5, 5, Phase.Raised), "stale or completed automatic sample");

        // Compare synthetic draws on the same sampled beat. Neither a hidden main view
        // nor a live thumbnail may consume the receipt before the host witnesses it.
        foreach (bool still in new[] { false, true })
        foreach (bool explicitHost in new[] { false, true })
        {
            using var queue = new StoryQueue((instructions, json, n, budget, cancelled) => still ? No : Yes);
            Wait(() => queue.Ready, "camera test provider");
            var actor = Slot().Actor;
            int handle = actor.SpeakQueued(0, queue, still ?
                LanternLines.WelcomeVisitor(actor.Actor) : LanternLines.ExplainBell(actor.Actor));
            Poll(actor, 0);
            actor.Tick(910, true);
            actor.Tick(1040, true);
            bool Confirm() => still ? actor.ConfirmStill(handle, 1040) : actor.ConfirmVisible(handle, 1040);
            bool Draw(bool hostOnly, bool visible) =>
                LanternView.Pending(hostOnly, handle, 5, 5, actor.Status) && visible && Confirm();
            Check(handle != 0 && LanternView.Pending(false, handle, 5, 5, actor.Status), "missing sample");
            Check(!Draw(false, View(mask: 0)) && !Draw(false, View(auxiliary, texture: true)) &&
                  !Draw(false, View(auxiliary)) && actor.WeeklyReceipts == 0, "auxiliary camera earned a receipt");
            Check(!Draw(true, View()) && actor.WeeklyReceipts == 0, "host-only mode auto-confirmed");
            bool accepted = explicitHost ? Confirm() : Draw(false, View());
            Check(accepted && !Draw(false, View()) && !Confirm() && actor.WeeklyReceipts == 1,
                explicitHost ? "explicit witness lost or repeated" : "player draw lost or repeated");
        }
        Console.WriteLine($"LANTERN\tviews\t{_checks - start}");
    }

    static void QueueChecks()
    {
        const string no = "{\"choice\":0}";
        var explain = LanternLines.ExplainBell("ling");
        var welcome = LanternLines.WelcomeVisitor("ling");
        var slow = new Beat("ling", "shop", "door", "slow", "quiet", 0, 1, 0, 1, 0);
        int calls = 0;
        using (var started = new ManualResetEventSlim())
        using (var queue = new StoryQueue((instructions, prompt, count, timeout, cancelled) =>
        {
            Interlocked.Increment(ref calls);
            if (prompt.Contains("\"beat\":\"slow\""))
            {
                started.Set();
                while (!cancelled()) Thread.Sleep(1);
            }
            return prompt.Contains("\"beat\":\"welcome\"") ? no : Yes;
        }))
        {
            Wait(() => queue.Ready, "queue startup");
            var actors = new LanternDirector[StoryQueue.Capacity + 1];
            for (int i = 0; i < actors.Length; ++i) actors[i] = CastMember("slot" + i);
            int old = actors[0].SpeakQueued(0, queue, slow);
            Check(old > 0 && started.Wait(1000), "queue worker dispatch");
            for (int i = 1; i < StoryQueue.Capacity; ++i)
                Check(actors[i].SpeakQueued(0, queue, welcome) > 0 && actors[i].QueuePosition == i + 1,
                    "FIFO assignment");
            var extra = actors[StoryQueue.Capacity];
            Check(extra.SpeakQueued(0, queue, explain) == 0 && extra.Error == "queue_full" &&
                queue.Count == StoryQueue.Capacity, "queue bound");
            Check(actors[3].Tick(2350, true) == 0 && actors[3].Status == Phase.Late, "expired queued beat");
            Check(actors[2].ImportMemory("GCM1|lantern_lane|slot2|ling", 0) &&
                queue.Count == StoryQueue.Capacity - 2, "save switch did not remove queued beat");
            int fresh = actors[0].SpeakQueued(600, queue, explain);
            Check(fresh > old && actors[0].QueuePosition == queue.Count && actors[1].QueuePosition == 1,
                "interrupted speaker skipped the line");
            for (int i = 2; i < actors.Length; ++i) actors[i].Stop();
            for (int i = 0; i < 50; ++i) actors[0].Tick(600, true);
            Check(queue.Count == 2 && calls == 1 && !actors[0].EndLine(old), "retry or stale end");
            int other = actors[1].ActiveBeat;
            Poll(actors[1], 0);
            Poll(actors[0], 600);
            Check(queue.Count == 0 && calls == 3 && !actors[1].EndLine(fresh), "cross-save cancellation");
            actors[1].Tick(910, true);
            actors[0].Tick(1510, true);
            actors[0].Tick(1640, true);
            Check(actors[1].Status == Phase.Still && !actors[0].ConfirmVisible(other, 1640) &&
                !actors[0].ConfirmVisible(old, 1640) && actors[0].ConfirmVisible(fresh, 1640),
                "cross-save receipt");
            string left = actors[0].ExportMemory(1650), right = actors[1].ExportMemory(1650);
            Check(left.Contains("slot0|ling\nplayed|") && right.Contains("slot1|ling\nnone|") &&
                !right.Contains("played|"), "history crossed saves");
        }

        using (var first = new StoryQueue((i, p, n, t, stop) => Yes))
        using (var second = new StoryQueue((i, p, n, t, stop) => no))
        {
            var a = NewActor();
            int discarded = a.SpeakQueued(0, first, explain);
            Poll(a, 0);
            int replacement = a.SpeakQueued(600, second, explain);
            Poll(a, 600);
            Check(a.Tick(1510, true) == 0 && a.Status == Phase.Still && discarded != replacement &&
                !a.ConfirmVisible(discarded, 1510), "model handover replayed an answer");
        }

        using (var queue = new StoryQueue((i, p, n, t, stop) => Yes))
        {
            var rebased = NewActor();
            int oldHandle = 0;
            foreach (long clock in new long[] { 100000, 25000, 0 })
            {
                int handle = rebased.SpeakQueued(clock, queue, explain);
                Poll(rebased, clock);
                rebased.Tick(clock + 910, true);
                Check(rebased.Tick(clock + 1040, true) > .024f &&
                    !rebased.ConfirmVisible(oldHandle, clock + 1040) && rebased.ConfirmVisible(handle, clock + 1040),
                    "gesture clock or stale callback after save rebase");
                oldHandle = handle;
                if (clock == 100000)
                    Check(rebased.ImportMemory(rebased.ExportMemory(clock + 1040), 0), "lower-clock import");
                if (clock == 25000) Check(rebased.ClearMemory(0), "lower-clock clear");
            }
            rebased.Stop();
        }

        using (var queue = new StoryQueue((i, p, n, t, stop) => Yes))
        {
            var abandoned = NewActor();
            var next = CastMember("other");
            abandoned.SpeakQueued(0, queue, new Beat("ling", "shop", "door", "lost", "quiet",
                0, 1, 0, 1, 0, durationMs: 60, accentMs: 1, expiryMs: 35));
            int other = next.SpeakQueued(0, queue, welcome);
            Thread.Sleep(55);
            Poll(next, 0);
            Check(other != 0 && abandoned.Tick(0, true) == 0 && abandoned.Status == Phase.Late &&
                next.Status == Phase.Queued, "unticked head starved the cast");
            next.Stop();
        }

        using (var entered = new ManualResetEventSlim())
        using (var release = new ManualResetEventSlim())
        using (var queue = new StoryQueue((i, p, n, t, stop) =>
        {
            entered.Set();
            release.Wait(1200);
            return Yes;
        }))
        {
            Wait(() => queue.Ready, "async queue start");
            var actor = NewActor();
            actor.SpeakQueued(0, queue, explain);
            Check(entered.Wait(1200), "async dispatch");
            var closing = queue.CloseAsync();
            Check(!closing.IsCompleted && queue.Error == "closed" && queue.Count == 0 &&
                actor.Tick(10, true) == 0 && actor.Status == Phase.Unavailable, "close blocked the caller");
            release.Set();
            Check(closing.Wait(1500), "shutdown completion");
        }

        // Simulate a rapid detach/reattach while the previous shutdown is still outstanding.
        var retiring = new TaskCompletionSource<bool>();
        string missing = Path.GetFullPath("missing");
        var firstScene = new StoryQueue(missing, GameCueLantern.WorkerSha256, retiring.Task);
        var nextScene = new StoryQueue(missing, GameCueLantern.WorkerSha256, firstScene.CloseAsync());
        try
        {
            Check(!firstScene.Ready && firstScene.Error == "closed" &&
                !nextScene.Ready && nextScene.Error == "", "overlapping launches");
            retiring.SetResult(true);
            Wait(() => nextScene.Ready || nextScene.Error != "", "deferred startup");
            Check(nextScene.Error == "missing" && firstScene.Error == "closed", "retired model restarted");
        }
        finally
        {
            retiring.TrySetResult(true);
            firstScene.Dispose();
            nextScene.Dispose();
        }

        var shared = new LanternCast();
        var isolated = new LanternCast();
        try
        {
            Check(shared.Acquire(missing, GameCueLantern.WorkerSha256, false) &&
                isolated.Acquire(missing, GameCueLantern.WorkerSha256, true) &&
                shared.Queue != isolated.Queue, "explicit isolated lease");
            var last = shared.Release();
            Check(shared.Acquire(missing, GameCueLantern.WorkerSha256, false), "re-enable failed");
            Wait(() => shared.Queue.Ready || shared.Queue.Error != "", "lease restart");
            Check(last.IsCompleted && shared.Queue.Error == "missing" &&
                isolated.Queue.Error != "closed", "lease retirement mismatch");
        }
        finally
        {
            shared.Release().Wait();
            isolated.Release().Wait();
        }
    }

    static void WeeklyChecks()
    {
        int startChecks = _checks;
        var slot = Slot();
        var a = slot.Actor;
        var b = Slot("elsewhere", "mei").Actor;
        var explain = LanternLines.ExplainBell(a.Actor);
        var welcome = LanternLines.WelcomeVisitor(a.Actor);
        Check(slot.Matches("lantern_lane", "counter", "ling", true) &&
            !slot.Matches("elsewhere", "counter", "ling", true) &&
            !slot.Matches("lantern_lane", "other", "ling", true) &&
            !slot.Matches("lantern_lane", "counter", "mei", true) &&
            !slot.Matches("lantern_lane", "counter", "ling", false), "slot reused with different identity");
        Check(a.WeeklyTrendsEnabled && a.WeeklyReceipts == 0 && !NewActor().WeeklyTrendsEnabled, "defaults");
        string prompt = null;
        const string weights = "\"weeks_same_beat_tone_weight\":";
        const string trendHeader = "GCR1|lantern_lane|counter|ling|index_raise|" +
            "explain/emphatic,welcome/calm,listen/quiet,new_clue/excited";
        int calls = 0;
        using var entered = new ManualResetEventSlim();
        using var queue = new StoryQueue((instructions, json, n, budget, cancelled) =>
        {
            if (instructions != StoryAdvisor.Instructions || n != 1 || budget <= 0) return "invalid";
            Interlocked.Increment(ref calls);
            prompt = json;
            // StoryAdvisor serializes recent events before the current frame.
            string frame = json.Substring(json.LastIndexOf("\"beat\":", StringComparison.Ordinal));
            if (frame.Contains("\"beat\":\"slow\""))
            {
                entered.Set();
                while (!cancelled()) Thread.Sleep(1);
                return Yes; // A deliberately uncooperative late answer must be dropped.
            }
            if (frame.Contains("\"beat\":\"invalid\"")) return "{\"choice\":0,\"choice\":1}";
            return frame.Contains("\"beat\":\"welcome\"") ? No : Yes;
        });
        Wait(() => queue.Ready, "weekly provider");
        int lost = a.SpeakQueued(0, queue, welcome);
        Poll(a, 0);
        Check(a.Tick(910, true) == 0 && a.Status == Phase.AwaitingStill && a.WeeklyReceipts == 0 &&
            !a.ConfirmStill(lost, 911) && !a.ConfirmVisible(lost, 910), "zero credited before visible frame");
        Check(a.Tick(2350, true) == 0 && a.Status == Phase.Late && !a.ConfirmStill(lost, 2350) &&
            a.ExportMemory(2350) == Envelope("L2", Header + Divider + trendHeader + "\n2350"), "unseen zero");
        int unseen = a.SpeakQueued(2500, queue, explain);
        Poll(a, 2500);
        a.Tick(3410, true);
        Check(a.Tick(3540, true) > .024f && !a.ConfirmStill(unseen, 3540) && a.WeeklyReceipts == 0,
            "unseen lift or wrong receipt");
        a.Stop();
        Check(!a.ConfirmVisible(unseen, 3540) && a.WeeklyReceipts == 0, "cut lift earned a habit");
        int real = a.SpeakQueued(4000, queue, explain);
        Poll(a, 4000);
        Check(!prompt.Contains(weights) && !prompt.Contains("lantern_lane") && !prompt.Contains("counter"),
            "empty weekly data or scope leaked");
        a.Tick(4910, true);
        Check(a.Tick(5040, true) > .024f && !a.ConfirmVisible(unseen, 5040) && a.ConfirmVisible(real, 5040) &&
            !a.ConfirmVisible(real, 5040) && a.WeeklyReceipts == 1, "lift receipt uniqueness");
        int still = a.SpeakQueued(25000, queue, welcome);
        Poll(a, 25000);
        Check(!prompt.Contains(weights), "different beat inherited trends");
        a.Tick(25910, true);
        Check(!a.ConfirmStill(real, 25910) && a.ConfirmStill(still, 25910) && !a.ConfirmStill(still, 25910) &&
            a.Status == Phase.Still && a.WeeklyReceipts == 2, "still receipt uniqueness");
        string recent = Header + "\nplayed|20960|shop|lost_property|explain|emphatic|index_raise" +
            "\nnone|90|shop|first_visit|welcome|calm|none";
        string trends = trendHeader + "\n26000\n0|0|1\n1|1|0";
        string saved = a.ExportMemory(26000);
        Check(saved == Envelope("L2", recent + Divider + trends), "L2 payload or digest");
        Check(a.ImportMemory(saved, 0) && a.ExportMemory(0) == saved && a.WeeklyReceipts == 2, "L2 rebase");
        Check(a.ImportMemory(recent, 0) && a.WeeklyReceipts == 0 &&
            a.ExportMemory(0) == Envelope("L2", recent + Divider + trendHeader + "\n0"), "legacy invented trends");
        Check(a.ImportMemory(Envelope("L1", recent), 0) && a.WeeklyReceipts == 0, "L1 migration");
        foreach (string damaged in new[]
        {
            null, saved + "x", "L2 " + new string('0', 64) + saved.Substring(67),
            Envelope("L1", recent + Divider + trends), Envelope("L2", recent + Divider),
            Envelope("L2", recent + Divider + trends + Divider + trends),
            Envelope("L2", recent + Divider + trends.Replace("ling", "mei")),
            Envelope("L2", recent.Replace("counter", "other") + Divider + trends),
            Envelope("L2", recent + Divider + trends.Replace("listen/quiet", "listen/warm")),
            Envelope("L2", recent + Divider + trends.Replace("1|1|0", "1|256|0")),
            Envelope("L2", recent + Divider + trends.Replace("1|1|0", "0|1|0")),
            new string('x', 13000)
        })
        {
            Check(!a.ImportMemory(damaged, 0) && a.SpeakQueued(25000, queue, explain) == 0 &&
                a.Status == Phase.Invalid && a.ExportMemory(25000) == "", "bad save did not fail closed");
            Check(a.ImportMemory(saved, 0) && a.WeeklyReceipts == 2, "blocked reload");
        }
        var optedOut = Slot(weekly: false).Actor;
        Check(!optedOut.WeeklyTrendsEnabled && !optedOut.ImportMemory(saved + "x", 0) &&
            optedOut.ImportMemory(saved, 0) && optedOut.ExportMemory(0) == recent &&
            optedOut.WeeklyReceipts == 0, "opt-out did not validate and drop trends");
        int noTrend = optedOut.SpeakQueued(25000, queue, welcome);
        Poll(optedOut, 25000);
        optedOut.Tick(25910, true);
        Check(!prompt.Contains(weights) && optedOut.Status == Phase.AwaitingStill &&
            optedOut.ConfirmStill(noTrend, 25910) && optedOut.WeeklyReceipts == 0, "opt-out visibility");

        // Cross a week while queued. Only the live ticket's owner can supply weights at dispatch.
        var slow = new Beat("mei", "shop", "door", "slow", "quiet", 0, 1, 0, 1, 0);
        int prior = calls;
        int other = b.SpeakQueued(0, queue, slow);
        Check(other != 0 && entered.Wait(1000), "hold the shared worker");
        long boundary = Week - 26000;
        int queued = a.SpeakQueued(boundary - 8, queue, explain);
        Check(queued != 0 && a.QueuePosition == 2 && calls == prior + 1, "dispatch out of order");
        Check(b.ClearMemory(0) && queue.Count == 1 && !b.ConfirmVisible(queued, 0), "clear affected peer");
        Poll(a, boundary);
        Check(calls == prior + 2 && prompt.Contains(weights + "{\"none\":0,\"index_raise\":7}") &&
            !prompt.Contains("mei") && !prompt.Contains("elsewhere"), "stale weights at week rollover");
        a.Tick(boundary + 902, true);
        Check(a.Tick(boundary + 1032, true) > .024f && !a.ConfirmVisible(other, boundary + 1032) &&
            a.ConfirmVisible(queued, boundary + 1032) && a.WeeklyReceipts == 3 && b.WeeklyReceipts == 0,
            "late or cross-actor lift");
        int interjected = a.SpeakQueued(boundary + 26000, queue, welcome);
        Poll(a, boundary + 26000);
        Check(prompt.Contains(weights + "{\"none\":7,\"index_raise\":0}"), "zero trend missing");
        a.Tick(boundary + 26910, true);
        Check(a.SpeakQueued(boundary + 26910, queue, LanternLines.WelcomeVisitor("mei")) == 0 &&
            !a.ConfirmStill(interjected, boundary + 26910) && a.WeeklyReceipts == 3, "interrupted still");
        int veto = a.SpeakQueued(boundary + 28000, queue, welcome);
        Poll(a, boundary + 28000);
        a.Tick(boundary + 28910, true);
        Check(a.Tick(boundary + 28911, false) == 0 && !a.ConfirmStill(veto, boundary + 28911) &&
            a.WeeklyReceipts == 3, "revoked still");
        Check(a.ImportMemory(saved, 0) && !a.ConfirmVisible(queued, boundary + 1032), "late after load");
        int last = a.SpeakQueued(7 * Week, queue, explain);
        Poll(a, 7 * Week);
        Check(prompt.Contains(weights + "{\"none\":0,\"index_raise\":1}") && prompt.Contains("\"recent\":[]"),
            "week seven weight or short history");
        Check(a.ImportMemory(saved, 0) && !a.EndLine(last), "reload did not revoke queued reply");
        int expired = a.SpeakQueued(8 * Week - 26000, queue, explain);
        Poll(a, 8 * Week - 26000);
        Check(expired > 0 && !prompt.Contains(weights) && a.WeeklyReceipts == 0, "eight-week expiry");
        Check(a.ClearMemory(0) && !a.EndLine(expired) &&
            a.ExportMemory(0) == Envelope("L2", Header + Divider + trendHeader + "\n0"), "clear pair");
        var invalid = new Beat("ling", "shop", "door", "invalid", "calm", 1, 1, 1, 1, 1);
        a.SpeakQueued(0, queue, invalid);
        Poll(a, 0);
        Check(a.Status == Phase.Invalid && a.WeeklyReceipts == 0 && !a.MemorySummary().Contains("\"kind\""),
            "bad wire became stillness");
        Check(!b.ImportMemory(saved, 0) && b.ClearMemory(0), "cross-save load");
        int working = b.SpeakQueued(0, queue, LanternLines.ExplainBell("mei"));
        Poll(b, 0);
        Check(!prompt.Contains(weights) && !prompt.Contains("ling") && b.WeeklyReceipts == 0,
            "other actor inherited history");
        Check(b.EndLine(working) && !a.EndLine(working), "wrong end callback");
        int deferred = a.SpeakQueued(500, queue, welcome);
        Poll(a, 500);
        a.Tick(1410, true);
        Check(a.Status == Phase.AwaitingStill && a.ImportMemory(saved, 0) && !a.ConfirmStill(deferred, 1410) &&
            a.WeeklyReceipts == 2, "save load accepted old still callback");
        int staleZero = a.SpeakQueued(25000, queue, welcome);
        Poll(a, 25000);
        a.Tick(25910, true);
        Check(a.Status == Phase.AwaitingStill && b.SpeakQueued(25000, queue, LanternLines.ExplainBell("mei")) != 0,
            "second actor after held reply");
        Poll(b, 25000);
        b.Tick(25910, true);
        int staleLift = b.ActiveBeat;
        Check(b.Tick(26040, true) > .024f && a.WeeklyReceipts == 2 && b.WeeklyReceipts == 0, "receipt barrier");
        Check(queue.CloseAsync().Wait(1000) && !a.ConfirmStill(staleZero, 25910) &&
            !b.ConfirmVisible(staleLift, 26040) && a.WeeklyReceipts == 2 && b.WeeklyReceipts == 0,
            "closed queue credited former actors");
        a.Stop();
        b.Stop();
        Console.WriteLine($"LANTERN\tweekly\t{_checks - startChecks}\t{calls}");
    }

    static void ProviderSelection()
    {
        // Register callbacks only. None of these local configurations receives a Submit.
        using (var invalid = new StoryQueue(0, "local"))
            Check(!invalid.Ready && invalid.Error == "local_config", "invalid port selected another provider");
        using (var invalid = new StoryQueue(65535, "bad model"))
            Check(!invalid.Ready && invalid.Error == "local_config", "invalid model selected another provider");
        var first = new LanternCast();
        var peer = new LanternCast();
        var wrong = new LanternCast();
        try
        {
            Check(first.AcquireLocal(65535, "studio/test", false) && peer.AcquireLocal(65535, "studio/test", false) &&
                first.Queue == peer.Queue, "local worker lease");
            Wait(() => first.Queue.Ready, "local provider registration");
            Check(first.Queue.Count == 0 && !wrong.AcquireLocal(65534, "studio/test", false) &&
                !wrong.AcquireLocal(65535, "studio/other", false) &&
                !wrong.Acquire(Path.GetFullPath("missing"), GameCueLantern.WorkerSha256, false), "provider scope");
            Check(first.Release().IsCompleted && peer.Queue.Ready && peer.Queue.Count == 0, "idle client retirement");
        }
        finally
        {
            first.Release().Wait();
            peer.Release().Wait();
            wrong.Release().Wait();
        }
    }

    static void SharedModel(string directory)
    {
        var left = new LanternCast();
        var right = new LanternCast();
        var wrong = new LanternCast();
        var a = Slot().Actor;
        var b = Slot("another_save", "mei").Actor;
        try
        {
            Check(left.Acquire(directory, GameCueLantern.WorkerSha256, false) &&
                right.Acquire(directory, GameCueLantern.WorkerSha256, false) &&
                left.Queue == right.Queue && !left.Acquire(directory, GameCueLantern.WorkerSha256, false),
                "cast did not share one local worker");
            Check(!wrong.Acquire(directory, new string('0', 64), false) &&
                !wrong.Acquire(directory + "_other", GameCueLantern.WorkerSha256, false),
                "worker scope mismatch");
            StoryQueue queue = left.Queue;
            Wait(() => queue.Ready || queue.Error != "", "shared model startup", 18000);
            Check(queue.Ready, "shared worker error " + queue.Error);
            int stale = a.SpeakQueued(0, queue, LanternLines.RevealClue(a.Actor));
            int second = b.SpeakQueued(0, queue, LanternLines.WelcomeVisitor(b.Actor));
            Check(stale > 0 && second > stale && queue.Count == 2 && !b.EndLine(stale), "actor swap");
            Thread.Sleep(20);
            int fresh = a.SpeakQueued(600, queue, LanternLines.ExplainBell(a.Actor));
            Check(fresh > second && b.QueuePosition == 1 && a.QueuePosition == 2, "replacement priority");
            Poll(b, 0);
            Poll(a, 600);
            b.Tick(910, true);
            Check(b.Status == Phase.AwaitingStill && b.WeeklyReceipts == 0 && !b.ConfirmStill(stale, 910) &&
                b.ConfirmStill(second, 910) && b.WeeklyReceipts == 1, "shared zero receipt");
            a.Tick(1510, true);
            a.Tick(1640, true);
            Check(b.Status == Phase.Still && !a.ConfirmVisible(second, 1640) &&
                !a.ConfirmVisible(stale, 1640) && a.ConfirmVisible(fresh, 1640), "actor result mismatch");
            long raiseMs = a.ReplyMs, stillMs = b.ReplyMs;
            string saved = a.ExportMemory(1650);
            Check(saved.Contains("counter|ling\nplayed|") && a.WeeklyReceipts == 1 &&
                b.ExportMemory(1650).Contains("another_save|mei\nnone|"), "real history crossed actors");
            var restored = Slot().Actor;
            Check(restored.ImportMemory(saved, 0) && restored.WeeklyReceipts == 1, "real weekly reload");
            int nextWeek = restored.SpeakQueued(Week, queue, LanternLines.ExplainBell(restored.Actor));
            Poll(restored, Week);
            restored.Tick(Week + 910, true);
            bool still = restored.Status == Phase.AwaitingStill;
            Check(still ? restored.ConfirmStill(nextWeek, Week + 910) :
                restored.Tick(Week + 1040, true) > .024f && restored.ConfirmVisible(nextWeek, Week + 1040),
                "weekly CPU decision");
            Check(restored.WeeklyReceipts == 2 && b.WeeklyReceipts == 1, "weekly CPU memory crossed cast");
            Console.WriteLine($"LANTERN\tweekly_cpu\t{(still ? "still" : "raise")}\t{restored.ReplyMs}\t{restored.WeeklyReceipts}");
            restored.Stop();
            Check(b.ClearMemory(2000) && b.SpeakQueued(2000, queue, LanternLines.RevealClue(b.Actor)) > 0,
                "survivor line");
            Check(left.Release().IsCompleted && queue.Count == 1 && queue.Error == "",
                "disabled actor took down the peer");
            Poll(b, 2000);
            b.Tick(2910, true);
            Check(b.Status == Phase.Lifting && b.Tick(3040, true) > 0 &&
                b.ConfirmVisible(b.ActiveBeat, 3040), "remaining actor lost its lift");
            b.Stop();
            var shutdown = right.Release();
            Check(queue.Error == "closed" && shutdown.Wait(2500), "final release");
            Console.WriteLine($"LANTERN\tcast\t{raiseMs}\t{stillMs}\t{b.ReplyMs}");
        }
        finally
        {
            a.Stop();
            b.Stop();
            left.Release().Wait();
            right.Release().Wait();
            wrong.Release().Wait();
        }
    }

    static void Lifecycle()
    {
        using (var worker = new StoryWorker())
        using (var entered = new ManualResetEventSlim())
        {
            int host = Thread.CurrentThread.ManagedThreadId;
            string prompt = "";
            Check(worker.StartProvider((instructions, json, count, timeout, cancelled) =>
            {
                if (Thread.CurrentThread.ManagedThreadId == host || instructions != StoryAdvisor.Instructions ||
                    count != 1 || timeout <= 0) return "wrong worker";
                prompt = json;
                if (json.Contains("\"beat\":\"slow\""))
                {
                    entered.Set();
                    while (!cancelled()) Thread.Sleep(1);
                }
                return json.Contains("\"beat\":\"bad\"") ? "{\"choice\":1,\"choice\":1}" : Yes;
            }), "provider");
            Ready(worker);
            var a = NewActor();
            var line = LanternLines.ExplainBell(a.Actor);
            Check(a.Speak(0, worker, default) == 0 && a.Speak(0, worker, line, false) == 0, "veto");
            Check(a.Speak(0, worker, new Beat("ling", "s", "p", "b", "t", float.NaN, 0, 0, 0, 0)) == 0 &&
                a.Status == Phase.Invalid, "bad delivery");
            Check(a.Speak(0, worker, new Beat("ling", "s", "p", "b", "t", 0, 0, 0, 0, 0,
                accentMs: 2350)) == 0, "empty accent window");
            var slow = new Beat("ling", "shop", "door", "slow", "quiet", 0, 1, 0, 1, 0);
            int old = a.Speak(0, worker, slow);
            Check(old > 0 && entered.Wait(1200), "worker never entered");
            Check(a.Speak(500, worker, LanternLines.ListenAtDoor("guest")) == 0 && !worker.Busy, "speaker cut");
            Ready(worker);
            Check(worker.Poll() == null, "cancelled worker leaked a result");
            int next = a.Speak(600, worker, line);
            Check(next > old && !a.EndLine(old), "stale line end");
            Poll(a, 600);
            Check(a.Status == Phase.Queued && a.Tick(1509, true) == 0, "early result");
            Check(a.Tick(1510, false) == 0 && a.Tick(1650, true) == 0 && a.ActiveBeat == 0, "pause replay");
            Check(a.ExportMemory(1700) == Header, "cancelled receipt");
            int expired = a.Speak(2000, worker, line);
            Poll(a, 2000);
            Check(expired > next && a.Tick(4350, true) == 0 && a.Status == Phase.Late, "exact expiry");
            int offscreen = a.Speak(4400, worker, line);
            Poll(a, 4400);
            a.Tick(5310, true);
            Check(a.Tick(5420, true) > 0 && !a.ConfirmVisible(offscreen, 5421), "stale frame");
            Check(a.Tick(6740, true) == 0 && a.Status == Phase.Unseen && a.ExportMemory(6800) == Header,
                "culled gesture counted");
            var observed = new Beat("ling", "shop", "lost_property", "explain", "emphatic",
                .87f, .4f, .14f, .68f, .82f, observation: "bell_rang");
            int live = a.Speak(7000, worker, observed);
            Poll(a, 7000);
            Check(prompt.Contains("bell_rang") && prompt.Contains("\"traits\":[\"expressive\"]") &&
                !prompt.Contains("lantern_lane") && !prompt.Contains("counter") && !prompt.Contains("ling"),
                "prompt scope or observation");
            Check(a.Tick(7910, true) == 0 && !a.ConfirmVisible(live, 7910), "invisible onset");
            Check(a.Tick(8040, true) > .024f && !a.ConfirmVisible(old, 8040) && a.ConfirmVisible(live, 8040) &&
                !a.ConfirmVisible(live, 8040), "receipt identity");
            Check(a.EndLine(live) && a.Weight == 0 && !a.EndLine(live), "active cut");
            string memory = a.ExportMemory(8100);
            Check(memory.Contains("played|60|shop|lost_property|explain|emphatic|index_raise") &&
                memory.Split('\n').Length == 3, "played history");
            var restored = NewActor();
            Check(restored.ImportMemory(memory, 0) && restored.ExportMemory(0) == memory, "rebase");
            Check(restored.Speak(5000, worker, line) == 0 && restored.Status == Phase.Guarded, "cooldown bypass");
            Check(!restored.ImportMemory(memory.Replace("ling", "guest"), 5001) &&
                restored.Speak(25000, worker, line) == 0 && restored.Status == Phase.Invalid,
                "foreign save accepted");
            Check(restored.ClearMemory(0) && restored.ExportMemory(0) == Header, "clear");
            Check(restored.Speak(0, worker, line) > 0 && restored.ImportMemory(memory, 1) &&
                restored.Tick(1500, true) == 0 && !worker.Busy, "load left pending work");
            Ready(worker);
            Check(restored.ClearMemory(0), "reset");
            var bad = new Beat("ling", "shop", "door", "bad", "calm", 1, 1, 1, 1, 1);
            restored.Speak(0, worker, bad);
            Poll(restored, 0);
            Check(restored.Status == Phase.Invalid && restored.ExportMemory(1) == Header, "malformed answer");
            Check(restored.Speak(600, worker, line) > 0 && restored.Tick(599, true) == 0 &&
                restored.Status == Phase.Invalid && restored.ExportMemory(600) == "", "rollback");
            Ready(worker);

            // Identical story, seed and model reply. The host's voice controls only alter the curve.
            string firstPrompt = null;
            float firstWeight = 0;
            var soft = new Beat("ling", line.Scene, line.Plot, line.Id, line.Tone, .1f, .2f, .9f, .2f, .1f);
            foreach (var reading in new[] { line, soft })
            {
                var voice = NewActor();
                int id = voice.Speak(0, worker, reading);
                Poll(voice, 0);
                voice.Tick(910, true);
                float value = voice.Tick(1060, true);
                Check(value > 0 && voice.Status == Phase.Lifting, "delivery never began");
                if (firstPrompt == null) { firstPrompt = prompt; firstWeight = value; }
                else Check(prompt == firstPrompt && Math.Abs(firstWeight - value) > .05f, "delivery leaked or ignored");
                Check(voice.Tick(1060, false) == 0 && !voice.ConfirmVisible(id, 1060) &&
                    voice.ExportMemory(1060) == Header, "interrupted before camera receipt");
            }
        }
        using (var missing = new StoryWorker())
        {
            Check(missing.Start(Path.GetFullPath("missing")), "missing start");
            Wait(() => missing.Error != "", "missing worker");
            var actor = NewActor();
            Check(actor.Speak(0, missing, LanternLines.ExplainBell(actor.Actor)) == 0 &&
                actor.Error == "missing" && actor.Status == Phase.Unavailable, "missing sidecar");
        }
    }

    static string Trial(StoryWorker worker, Beat line, bool expectLift, string memory = null, string after = "")
    {
        var actor = NewActor();
        long start = memory == null ? 0 : 25000;
        if (memory != null) Check(actor.ImportMemory(memory, 0), "reload");
        int handle = actor.Speak(start, worker, line);
        Check(handle != 0, "guarded trial");
        int polls = Poll(actor, start);
        Check(actor.Status == Phase.Queued, "worker trial " + actor.Status + " " + actor.Error);
        long accent = start + line.AccentMs;
        actor.Tick(accent, true);
        bool lift = actor.Status == Phase.Lifting;
        Check(lift || actor.Status == Phase.Still, "no worker decision");
        float peak = 0;
        bool shown = false;
        for (long t = accent + 16; t < accent + 1500; t += 16)
        {
            float v = actor.Tick(t, true);
            peak = Math.Max(peak, v);
            if (v > LanternDirector.VisibleWeight && !shown)
                shown = actor.ConfirmVisible(handle, t); // Synthetic host receipt, no renderer in this test.
        }
        string name = line.Id + (memory == null ? "" : "_after_" + after);
        Console.WriteLine($"LANTERN\tcase\t{name}\t{(lift ? "raise" : "still")}\t{actor.ReplyMs}\t{polls}\t{(int)(peak * 1000)}");
        Check(lift == expectLift && lift == shown && lift == (peak > 0) && actor.Weight == 0, "trial " + name);
        string saved = actor.ExportMemory(accent + 1500);
        Check(saved.Contains(lift ? "\nplayed|" : "\nnone|"), "trial save " + name);
        return saved;
    }

    public static void Main(string[] args)
    {
        Blend();
        PlayerViewChecks();
        Lifecycle();
        QueueChecks();
        WeeklyChecks();
        ProviderSelection();
        if (args.Length == 1)
        {
            using (var worker = new StoryWorker())
            {
                Check(worker.Start(args[0], GameCueLantern.WorkerSha256), "local launch");
                Ready(worker);
                string saved = Trial(worker, LanternLines.ExplainBell("ling"), true);
                Trial(worker, LanternLines.WelcomeVisitor("ling"), false);
                Trial(worker, LanternLines.ListenAtDoor("ling"), false);
                string clue = Trial(worker, LanternLines.RevealClue("ling"), true);
                // The repeat guard has elapsed in both cases. The model can still choose either response.
                Trial(worker, LanternLines.ExplainBell("ling"), true, saved, "explain");
                Trial(worker, LanternLines.ExplainBell("ling"), false, clue, "new_clue");
            }
            SharedModel(args[0]);
        }
        Console.WriteLine($"LANTERN\tdone\t{_checks}");
    }
}
