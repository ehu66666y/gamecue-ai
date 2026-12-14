using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using LSM.GameAI;

// Portable .NET/Unity Mono regression. A reviewer may be slow, malicious, or simply wrong.
static class CoordinationTests
{
    static int checks;
    static void Check(bool ok, string reason)
    {
        if (!ok) throw new Exception("Coordinator: " + reason);
        checks++;
    }

    sealed class Rig
    {
        internal readonly InteractionSession World;
        internal readonly Perception Eyes;
        internal readonly ReviewCoordinator Kernel;
        internal readonly string Actor;
        internal readonly Dictionary<string, string[]> Verbs = new Dictionary<string, string[]>
        {
            { "scan", new[] { "扫描", "scan" } }, { "inspect", new[] { "examine", "检查" } }
        };
        internal readonly ReviewOption[] Options = {
            new ReviewOption("vault.a", "Window terminal"), new ReviewOption("vault.b", "Door terminal") };
        internal long Epoch = 1, Count, Tick = 2, Revision = 1;
        internal PerceptionFrame Frame;
        internal Rig(bool enabled = true, string actor = "mei", InteractionSession world = null)
        {
            Actor = actor;
            World = world ?? new InteractionSession(Epoch);
            Eyes = new Perception(Actor, Epoch);
            Kernel = new ReviewCoordinator(World, Eyes, Verbs, enabled, ttl: 15);
        }

        internal PerceptionFrame See(int n = 2, int generation = 1, bool swap = false, bool block = false,
            float distance = 1, bool covered = false, bool extra = false)
        {
            var items = new List<ObservedItem>();
            for (int i = 0; i < n; i++)
                items.Add(new ObservedItem("vault." + (char)('a' + i), i == 1 ? generation : 1,
                    i == 0 ? "Mint terminal" : "Amber terminal", new[] { block && i == 1 ? "inspect" : "scan" },
                    new[] { "physical" }, new[] { "terminal", "终端", i == 0 ? "mint" : "amber" }, i == 1 ? distance : 1));
            if (extra)
                items.Add(new ObservedItem("outside", 3, "Memory", new[] { "scan" }, new[] { "off" }));
            if (swap) items.Reverse();
            var signals = covered ? new[] { Percept.Sound("left") } : items.Select(it => Percept.Sight(it)).ToArray();
            return Frame = Eyes.Sample(Actor, Epoch, Revision, Tick, ++Count, signals, items.ToArray());
        }

        internal ReviewJob Start(int deadline = 3000)
        {
            var turn = Kernel.Ask("scan terminal", See());
            Check(turn.Route == "clarify" && turn.Reason == "ambiguous", "local ambiguity " + turn.Route + " " + turn.Reason);
            var job = Kernel.BeginReview(turn, Frame, "Scan the terminal by the door", "en", Options, deadline);
            Check(job != null && Kernel.AwaitingReview && !Kernel.Current.CanConfirm, "start");
            return job;
        }
    }

    static ReviewReply Pick(ReviewJob job, string choice = "c2", string source = "gguf",
        string decision = "preview", string reason = "ok") =>
        new ReviewReply(job.Request.Id, job.Request.Revision, decision, choice, source, reason);
    static string Allow(Interaction _) => "";
    static bool Never(Interaction _) => throw new Exception("Unauthorized effect");

    static void Local()
    {
        var r = new Rig(false);
        var k = r.Kernel;
        var ticket = k.Ask("scan mint", r.See());
        Check(ticket.CanConfirm && k.CandidateIds.Length == 0, "local default");
        Check(k.BeginReview(ticket, r.Frame, "text", "en", r.Options, verifyPreview: true) == null &&
            ticket.CanConfirm, "default no review");
        Check(!k.Confirm(ticket, r.Frame, Allow) && !ticket.CanConfirm, "fresh sample required");
        ticket = k.Ask("scan mint", r.See());
        Check(k.Confirm(ticket, r.See(), Allow), "local confirm");
        Check(!k.Settle(ticket, r.See(covered: true), Allow, Never), "occlusion");
        ticket = k.Ask("scan mint", r.See());
        Check(!k.Confirm(ticket, r.See(), _ => { r.See(); return ""; }), "resample inside callback");
        ticket = k.Ask("scan mint", r.See());
        Check(!k.Confirm(ticket, r.See(), _ => { k.Invalidate(); return ""; }), "interrupt inside callback");
        var invalidated = k.Ask("scan mint", r.See());
        Check(k.Ask("stop", null).Route == "stale" && !invalidated.CanConfirm, "invalid frame revoked");
        var next = new Rig();
        foreach (var message in new[] { "stop", "don't scan mint", "what is that?", "取消", "别扫描终端" })
        {
            var t = next.Kernel.Ask(message, next.See());
            Check(!t.CanConfirm && next.Kernel.BeginReview(t, next.Frame, message, "en", next.Options, verifyPreview: true)
                == null, "no review for " + message + " -> " + t.Reason);
        }
    }

    static void Bindings()
    {
        var r = new Rig();
        var k = r.Kernel;
        var j = r.Start();
        Check(j.Request.Choices.Select(x => x.Id).SequenceEqual(new[] { "c1", "c2" }) &&
            j.Request.Choices.All(x => x.Kind == "custom") && j.Request.Choices[1].Rank == 2 &&
            j.Request.Id.Length == 32 && j.Request.Revision != 0, "projection");
        Check(k.Current.Token == "" && k.Current.Route == "review", "no pending action");
        r.Options[1] = new ReviewOption("vault.a", "Trap");
        var proposed = k.Finish(j, Pick(j), r.See(swap: true));
        Check(proposed.CanConfirm && proposed.TargetId == "vault.b" && proposed.Verb == "scan", "private map");
        Check(k.Finish(j, Pick(j, "c1"), r.See()) == null && proposed == k.Current, "reply replay");
        Check(!k.Settle(proposed, r.See(), Allow, Never), "no auto consent");
        Check(k.Confirm(proposed, r.See(), Allow), "reviewed confirm");
        int effects = 0;
        Check(k.Settle(proposed, r.See(), Allow, a => a.Target.Id == "vault.b" && ++effects == 1) &&
            effects == 1 && !k.Settle(proposed, r.See(), Allow, Never), "once");
        r = new Rig();
        k = r.Kernel;
        var old = k.Ask("scan mint", r.See());
        Check(k.CandidateIds.SequenceEqual(new[] { "vault.a" }) && old.CanConfirm, "name restriction");
        Check(k.BeginReview(old, r.Frame, "scan", "en", r.Options, verifyPreview: true) == null &&
            !old.CanConfirm && !k.Current.CanConfirm, "extra target revokes old preview");
        old = k.Ask("scan mint", r.See());
        j = k.BeginReview(old, r.Frame, "scan", "en", r.Options.Take(1).ToArray(), verifyPreview: true);
        Check(j != null && !old.CanConfirm && !k.Confirm(old, r.See(), Allow), "preview veto");
        proposed = k.Finish(j, Pick(j, "c1", "lan"), r.See());
        Check(proposed.CanConfirm && proposed.Token != old.Token && !k.Confirm(old, r.Frame, Allow), "new confirmation");
        Check(k.Ask("stop", r.See()).Route == "cancel" && !k.Confirm(proposed, r.Frame, Allow), "manual veto");
        var wide = k.Ask("scan terminal", r.See(9));
        Check(k.CandidateIds.Length == 0 && k.BeginReview(wide, r.Frame, "text", "en", r.Options) == null, "no truncation");
        foreach (ReviewOption[] wrong in new[] { null, Array.Empty<ReviewOption>(), new[] { r.Options[0], r.Options[0] },
            new[] { r.Options[0], new ReviewOption("vault.b", "  window terminal ") },
            new[] { r.Options[0], new ReviewOption("outside", "Other") },
            new[] { r.Options[0], new ReviewOption("vault.b", "not\nallowed") } })
        {
            var t = k.Ask("scan terminal", r.See(extra: true));
            Check(k.BeginReview(t, r.Frame, "public", "en", wrong) == null && !k.AwaitingReview, "malformed rank");
        }
    }

    static void Stale()
    {
        foreach (var change in Enumerable.Range(0, 13))
        {
            var r = new Rig();
            var k = r.Kernel;
            var j = r.Start();
            PerceptionFrame fresh;
            switch (change)
            {
                case 0: fresh = r.Frame; break;
                case 1: fresh = r.See(generation: 2); break;
                case 2: fresh = r.See(covered: true); break;
                case 3: fresh = r.See(block: true); break;
                case 4: fresh = r.See(distance: 2); break;
                case 5: r.Revision++; fresh = r.See(); break;
                case 6: r.Tick += 15; fresh = r.See(); break;
                case 7: fresh = new Rig(actor: "ren").See(); break;
                case 8: r.Eyes.Reset(++r.Epoch); r.World.Reset(r.Epoch); fresh = r.See(); break;
                case 9: fresh = r.See(); r.See(); break;
                case 10: fresh = r.See(extra: true); break;
                case 11: fresh = r.See(); r.World.Advance(r.Tick + 1); break;
                default: fresh = null; break;
            }
            var reply = k.Finish(j, Pick(j), fresh);
            Check(reply.Route == "stale" && !k.AwaitingReview && !reply.CanConfirm, "stale " + change);
        }
        var first = new Rig();
        var second = new Rig();
        var old = first.Kernel.Ask("scan mint", first.See());
        var freshWorld = second.Kernel.Ask("scan amber", second.See());
        Check(old.Token != freshWorld.Token && !second.Kernel.Confirm(old, second.See(), Allow) &&
              second.Kernel.Confirm(freshWorld, second.See(), Allow) &&
              !second.Kernel.Settle(old, second.See(), Allow, Never), "independent worlds");
        var a = new Rig();
        var b = new Rig(actor: "ren", world: a.World);
        var ja = a.Start();
        var jb = b.Start();
        Check(b.Kernel.Finish(ja, Pick(ja), b.See()) == null && b.Kernel.AwaitingReview, "foreign job");
        var pa = a.Kernel.Finish(ja, Pick(ja), a.See());
        var pb = b.Kernel.Finish(jb, Pick(jb), b.See());
        Check(a.Kernel.Confirm(pa, a.See(), Allow) && !b.Kernel.Confirm(pb, b.See(), Allow), "shared claim");
        a.Kernel.Invalidate();
    }

    sealed class Stub : IReviewTransport
    {
        internal ReviewRequest Query;
        internal readonly TaskCompletionSource<bool> Started = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
        internal readonly TaskCompletionSource<ReviewReply> Reply = new TaskCompletionSource<ReviewReply>();
        public Task<ReviewReply> ReviewAsync(ReviewRequest request, CancellationToken token)
        {
            Query = request;
            Started.TrySetResult(true);
            return Reply.Task; // Deliberately ignores cancellation.
        }
    }

    static async Task Failures()
    {
        var r = new Rig();
        var k = r.Kernel;
        foreach (var bad in new Func<ReviewJob, ReviewReply>[] { j => null, j => Pick(j, "c0"), j => Pick(j, "c3"),
            j => Pick(j, "vault.b"), j => Pick(j, "c01"), j => Pick(j, source: "local"), j => Pick(j, source: "other"),
            j => Pick(j, decision: "execute"), j => Pick(j, decision: "abstain"), j => Pick(j, reason: "timeout"),
            j => new ReviewReply("", j.Request.Revision, "preview", "c1", "gguf", "ok"),
            j => new ReviewReply(j.Request.Id, j.Request.Revision + 1, "preview", "c1", "gguf", "ok") })
        {
            var j = r.Start();
            var t = k.Finish(j, bad(j), r.See());
            Check(!t.CanConfirm && t.Reason == "invalid_review" && !k.AwaitingReview, "invalid response");
        }
        var revise = r.Start();
        Check(k.Finish(revise, Pick(revise, null, "remote", "abstain"), r.See()).Route == "clarify", "abstain");
        var run = r.Start();
        var stub = new Stub();
        var old = run.QueryAsync(stub);
        Check(await Task.WhenAny(stub.Started.Task, Task.Delay(2000)) == stub.Started.Task, "dispatch started");
        Check((await run.QueryAsync(stub)).Reason == "replay", "one dispatch");
        var stop = k.Ask("stop", r.See());
        Check(stop.Route == "cancel" && run.Cancellation.IsCancellationRequested, "sync withdrawal");
        Check((await old).Reason == "cancelled", "transport yields without provider");
        var latest = k.Ask("scan amber", r.See());
        stub.Reply.SetResult(Pick(run));
        Check(k.Finish(run, Pick(run), r.See()) == null && latest == k.Current && latest.CanConfirm, "late answer");
        // A transport can exhaust its own budget before the host stopwatch ticks.
        // Return a real timeout immediately, then try to substitute a valid-looking
        // result for the same job while the simulation clock is still paused.
        var preempted = r.Start(10000);
        var early = new Stub();
        early.Reply.SetResult(new ReviewReply(preempted.Request.Id, preempted.Request.Revision,
            "abstain", null, "local", "timeout"));
        var ended = await preempted.QueryAsync(early);
        Check(ended.Reason == "timeout", "transport deadline observed");
        var replacement = k.Finish(preempted, Pick(preempted), r.See());
        Check(replacement.Reason == "timeout" && !replacement.CanConfirm && !k.AwaitingReview,
            "transport deadline cannot reopen before wall deadline");
        var hung = r.Start(40);
        var sw = Stopwatch.StartNew();
        var late = await hung.QueryAsync(new Stub());
        Check(late.Reason == "timeout" && sw.ElapsedMilliseconds < 2500, "hung transport bounded wait");
        Check(k.Finish(hung, Pick(hung), r.See()).Reason == "timeout", "wall deadline while simulation paused");
        var never = r.Start();
        Check(k.Expire(17) && never.Cancellation.IsCancellationRequested && !k.AwaitingReview &&
              k.Finish(never, Pick(never), r.See()) == null, "expire");
        var recursive = r.Start();
        recursive.Cancellation.Register(() => { k.Ask("stop", r.Frame); throw new InvalidOperationException(); });
        Check(k.Finish(recursive, Pick(recursive), r.See()).Route == "stale", "reentrant cancellation");
    }

    static async Task Votes()
    {
        var rig = new Rig();
        var job = rig.Start();
        var q = job.Request;
        var k = rig.Kernel;
        var scores = new[] { -9000, 7001 };
        var language = new ReviewVote(q, "zh", scores, 6800, 400);
        scores[0] = 9999; // A worker may reuse its output buffer.
        var vectors = ReviewVote.Cosines(q, "retrieval", new float[] { 0.6f, 0.8f },
            new[] { new float[] { 0, 1 }, new float[] { 3, 4 } }, 9500, 2000);
        Check(vectors.Scores.SequenceEqual(new[] { 8000, 10000 }), "fixed-point cosine");
        var one = ReviewPlan.Combine(q, new[] { language });
        Check(one.Next == "review" && one.Reason == "quorum" && one.Decisive == 1, "default two families");
        Check(ReviewPlan.Combine(q, new[] { language }, 1).Next == "preview", "single family explicit");
        var yes = ReviewPlan.Combine(q, new[] { language, vectors });
        Check(yes.Next == "preview" && yes.Decisive == 2 && yes.ChoiceId == "c2" &&
            yes.Request.Choices[1].Rank == 1 && q.Choices[1].Rank == 2, "matching families");
        foreach (var bad in new[] { new ReviewVote(q, "zh", scores, 0, 1), null,
            new ReviewVote(q, "UPPER", scores, 0, 1), new ReviewVote(q, "x", new[] { 10001, 0 }, 0, 1),
            new ReviewVote(q, "x", new[] { 1 }, 0, 1), new ReviewVote(q, "x", scores, 0, 0) })
            Check(ReviewPlan.Combine(q, new[] { language, bad }) == null, "reject incomplete or duplicate ballot");
        foreach (var row in new[] { new float[] { float.NaN }, new float[] { float.PositiveInfinity },
                     new float[] { 0 }, new float[] { 1, 2 } })
            Check(ReviewVote.Cosines(q, "vector", new float[] { 1 }, new[] { row, row }, 1, 1) == null,
                "vector invalid");
        var tie = new ReviewVote(q, "scene", new[] { 9700, 9700 }, 8100, 1);
        var weak = ReviewPlan.Combine(q, new[] { language, tie, vectors });
        Check(weak.Next == "review" && weak.Decisive == 2 && weak.Reason == "uncertain", "weak vote veto");
        var disagree = new ReviewVote(q, "scene", new[] { 9700, 900 }, 8100, 500);
        var split = ReviewPlan.Combine(q, new[] { language, disagree, vectors });
        Check(split.Next == "review" && split.Disagreement && split.ChoiceId == null, "minority veto");
        for (int n = 2; n <= 16; n++)
        {
            var many = Enumerable.Range(0, n).Select(i => new ReviewVote(q, "v" + i, new[] { 55, 500 }, 400, 100)).ToArray();
            Check(ReviewPlan.Combine(q, many).Next == "preview", "family count");
        }
        var client = new Stub();
        var reply = await job.DecideAsync(yes, client);
        Check(reply.Source == "ensemble" && !client.Started.Task.IsCompleted, "consensus never shared");
        var t = k.Finish(job, reply, rig.See());
        Check(t.CanConfirm && t.Reason == "consensus" && t.TargetId == "vault.b", "local agreement preview only");
        var other = rig.Start();
        Check(ReviewPlan.Combine(other.Request, new[] { language }) == null &&
              (await other.DecideAsync(yes, client)).Reason == "invalid", "stale vote");
        Check(k.Finish(other, Pick(other, source: "ensemble"), rig.See()).Reason == "invalid_review",
            "provider cannot claim agreement");
        var fresh = rig.Start();
        var abstain = ReviewPlan.Combine(fresh.Request, new[] { new ReviewVote(fresh.Request, "en", scores, 0, 20) });
        Check((await fresh.DecideAsync(abstain)).Reason == "unavailable", "no provider fallback");
        var final = rig.Start();
        var ask = ReviewPlan.Combine(final.Request, new[] {
            new ReviewVote(final.Request, "en", new[] { 1, 9 }, 2, 5),
            new ReviewVote(final.Request, "zh", new[] { 0, 0 }, 2, 5) });
        client.Reply.SetResult(Pick(final, "c1", "lan"));
        reply = await final.DecideAsync(ask, client);
        Check(client.Query == ask.Request && client.Query.Choices[1].Rank == 1 &&
            k.Finish(final, reply, rig.See()).TargetId == "vault.a", "one escalation with rank hint");
    }

    static void Main()
    {
        Local();
        Bindings();
        Votes().GetAwaiter().GetResult();
        Stale();
        Failures().GetAwaiter().GetResult();
        Console.WriteLine("GAMECUE_COORDINATION checks=" + checks);
    }
}
