using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

// Separate offline executable. The runtime can be a referenced assembly.
static class ReferenceAdviceChecks
{
    const string Input = "Hand me the one nearest to it.";
    const string PublicText = "Which visible marker did I point at?";
    const string Red = "local_red", Blue = "local_blue", Tree = "local_tree", Bench = "local_bench";
    static SpeechHead model;
    static int checks;

    static void Need(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
        checks++;
    }

    // Blocking belongs to this console probe only. A real game polls on the game thread.
    static T Wait<T>(Task<T> work)
    {
        if (!work.Wait(10000)) throw new TimeoutException("Offline probe stalled.");
        return work.GetAwaiter().GetResult();
    }

    static string Label(string id)
    {
        switch (id)
        {
            case Tree: return "Potted fern";
            case Bench: return "Wooden seat";
            case Red: return "Crimson canopy";
            case Blue: return "Azure canopy";
            default: return null;
        }
    }

    sealed class Game
    {
        public readonly InteractionSession World = new InteractionSession(1);
        public readonly ReferenceAdvice Port;
        public readonly ReferencePort Plain;
        public string Actor = "local_actor", Given;
        public long Generation = 1, Revision = 27, Observed, Expires = 200;
        public double TreeX = 1;
        public bool Revoke, Single, Deny, LostAck, ThrowOnRead, StopOnCheck;
        public int Writes, Guards;
        public Action Reading;

        public Game(bool enabled = true, bool plain = false)
        {
            var reader = new SpeechReader(model, World, new Dictionary<string, string[]> {
                {"give", new[] {"递给我", "递", "give", "bring", "hand"}},
                {"inspect", new[] {"inspect", "查看"}}
            });
            reader.SetGlossary(new SpeechGlossary(new[] {
                "umbrella", "red umbrella", "blue umbrella", "红伞", "蓝伞", "tree", "bench"
            }));
            if (plain)
            {
                Plain = new ReferencePort(reader, Read, Guard, Apply);
                return;
            }
            Port = enabled ? new ReferenceAdvice(reader, Read, Guard, Apply, enableAdvice: true)
                           : new ReferenceAdvice(reader, Read, Guard, Apply);
        }

        ReferenceFrame Read()
        {
            Reading?.Invoke();
            if (ThrowOnRead) throw new InvalidOperationException("Observation unavailable.");
            var items = new[] {
                new ObservedItem(Red, Generation, "red umbrella", new[]{Revoke ? "inspect" : "give"}, Array.Empty<string>(),
                    new[]{"红伞"}, 9, 0),
                new ObservedItem(Blue, 1, "blue umbrella", new[]{"give"}, Array.Empty<string>(),
                    new[]{"蓝伞"}, 1, 1),
                new ObservedItem(Tree, 1, "tree", new[]{"inspect"}, Array.Empty<string>()),
                new ObservedItem(Bench, 1, "bench", new[]{"inspect"}, Array.Empty<string>())
            };
            return new ReferenceFrame(new TurnContext(Actor, Revision, items), Observed, Expires, new[] {
                new ReferencePoint(Red, Generation, 2, 0), new ReferencePoint(Blue, 1, 8, 0),
                new ReferencePoint(Tree, 1, TreeX, 0), new ReferencePoint(Bench, 1, 9, 0)
            }, Single ? new[] {Tree} : new[] {Tree, Bench});
        }

        string Guard(Interaction action)
        {
            Guards++;
            if (StopOnCheck) Port.Stop();
            return !Deny && action.Actor == Actor && action.Verb == "give" &&
                action.Target.Generation == (action.Target.Id == Red ? Generation : 1) ? "" : "denied";
        }

        bool Apply(Interaction action)
        {
            Writes++;
            Given = action.Target.Id;
            return action.State == "running" && !LostAck;
        }

        public ReferencePort.View Ask(long tick = 1)
        {
            var q = Port.Ask(Input, tick);
            Need(q == Port.Pending && q.Route == "clarify" && q.Reason ==
                (Single ? "which_object" : "which_reference") && q.Options.Count == 2, "actual question");
            return q;
        }

        public ReviewRequest Begin(ReferencePort.View q, long tick = 2, int deadline = 3000)
        {
            var r = Port.BeginReview(q, tick, PublicText, "en", Label, deadline);
            Need(r != null && Port.Pending == q && !Port.Running && Writes == 0, "issued one review");
            return r;
        }
    }

    static ReviewReply Reply(ReviewRequest r, string choice = "c2", string source = "gguf",
        string decision = "preview", string reason = "ok") =>
        new ReviewReply(r.Id, r.Revision, decision, choice, source, reason);

    sealed class Fake : IReviewTransport
    {
        public int Calls;
        public ReviewRequest Wire;
        public CancellationToken Token;
        public readonly ManualResetEventSlim Started = new ManualResetEventSlim(false);
        public readonly TaskCompletionSource<ReviewReply> Gate =
            new TaskCompletionSource<ReviewReply>(TaskCreationOptions.RunContinuationsAsynchronously);
        public Func<ReviewRequest, ReviewReply> Answer = r => Reply(r);
        public Task<ReviewReply> ReviewAsync(ReviewRequest r, CancellationToken token)
        {
            Interlocked.Increment(ref Calls);
            Wire = r;
            Token = token;
            Started.Set();
            // Deliberately ignore cancellation so late answers can race newer work.
            return Answer == null ? Gate.Task : Task.FromResult(Answer(r));
        }
    }

    static ReviewVote Vote(ReviewRequest r, string family) =>
        new ReviewVote(r, family, new[] {100, 9600}, 8000, 500);

    static ReviewReply Local(ReferenceAdvice port, ReviewRequest r, long tick = 3, Fake client = null) =>
        Wait(port.DecideAsync(r, new[] {Vote(r, "pointer"), Vote(r, "phrase")}, tick, client));

    static void LocalAndManual()
    {
        var g = new Game();
        var p = g.Port;
        var q = g.Ask();
        var r = g.Begin(q);
        var client = new Fake();
        Need(p.Finish(r, Reply(r), 2) == -1 && p.Pending == q, "forged before contact");
        var answer = Local(p, r, 3, client);
        Need(answer != null && answer.Source == "ensemble" && client.Calls == 0, "local agreement");
        Need(Wait(p.QueryAsync(r, client, 3)) == null && client.Calls == 0, "one dispatch");
        Need(p.Finish(r, Reply(r, "c2", "ensemble"), 3) == -1, "fabricated consensus");
        Need(Wait(Task.Run(() => p.Finish(r, answer, 3))) == -1, "worker cannot finish");
        Need(p.Finish(r, answer, 4) == 1 && p.Finish(r, answer, 4) == -1, "one display result");
        Need(p.BeginReview(q, 4, PublicText, "en", Label) == null, "no second job on a question");
        Need(q.Options[0] == Bench && q.Options[1] == Tree && p.Pending == q &&
            !p.Confirm(q, 4) && !p.Settle(q, 4) && !p.Running && g.Guards == 0 && g.Writes == 0,
            "no preview, guard or permission");
        var preview = p.Select(q, Bench, 5); // deliberately disagree with the suggestion
        Need(preview == p.Pending && preview.Route == "preview" && preview.TargetId == Blue &&
            !p.Settle(preview, 5) && !p.Confirm(q, 5), "player chooses a different row");
        Need(p.Confirm(preview, 6) && p.Running && !p.Confirm(preview, 6) && g.Writes == 0, "reservation only");
        Need(p.Settle(preview, 7) && !p.Settle(preview, 8) && g.Writes == 1 && g.Given == Blue &&
            !p.Running && p.Pending == null, "host writes exactly once");
    }

    static void PublicWire()
    {
        var g = new Game { Single = true, TreeX = 5 };
        var p = g.Port;
        var q = g.Ask();
        var requested = new List<string>();
        var r = p.BeginReview(q, 2, "Which visible canopy?", "en-US", id => {
            requested.Add(id);
            return Label(id);
        }, 3000);
        Need(r != null && requested.SequenceEqual(q.Options) && q.Options.SequenceEqual(new[] {Blue, Red}),
            "only exact offered IDs reached the allow-list");
        var clone = new ReviewRequest(r.Id, r.Revision, r.Text, r.Lang, r.DeadlineMs, r.Choices.ToArray());
        var client = new Fake();
        Need(Wait(p.QueryAsync(clone, client, 3)) == null && p.AwaitingReview &&
            !p.Expire(3) && client.Calls == 0, "request provenance before contact");
        bool readOnly = false;
        try { ((IList<ReviewChoice>)r.Choices)[0] = r.Choices[1]; }
        catch (NotSupportedException) { readOnly = true; }
        Need(readOnly, "immutable choices");
        var answer = Wait(p.DecideAsync(r, new[] {Vote(r, "pointer")}, 3, client));
        var wire = client.Wire;
        Need(client.Calls == 1 && wire != null && wire.Id == r.Id && wire.Id.Length == 32 &&
            wire.Revision == r.Revision && wire.Revision != g.Revision && wire.Text == "Which visible canopy?" &&
            wire.Lang == "en-US" && wire.DeadlineMs == 3000 && wire.Choices.Count == 2 &&
            wire.Choices.All(c => c.Kind == "custom") && wire.Choices[0].Id == "c1" &&
            wire.Choices[0].Label == Label(Blue) && wire.Choices[0].Rank == 2 &&
            wire.Choices[1].Id == "c2" && wire.Choices[1].Label == Label(Red) && wire.Choices[1].Rank == 1,
            "sanitized input and ranked public labels only");
        Need(p.Finish(clone, answer, 4) == -1 && p.Finish(r, Reply(r), 4) == -1 &&
            p.Finish(r, answer, 4) == 1 && p.Pending == q && g.Guards == 0 && g.Writes == 0,
            "only exact transport completion can mark a row");
        var shown = p.Select(q, Blue, 5);
        Need(shown.Route == "preview" && shown.TargetId == Blue &&
            p.BeginReview(shown, 5, PublicText, "en", Label) == null, "previews are ineligible");
        p.Stop();
    }

    static void DisabledAndPrivate()
    {
        var off = new Game(false);
        var disabled = off.Ask();
        int calls = 0;
        Need(off.Port.BeginReview(disabled, 2, PublicText, "en", id => { calls++; return Label(id); }) == null &&
            calls == 0 && off.Port.Select(disabled, Tree, 3).TargetId == Red, "default disabled, manual still works");
        off.Port.Stop();
        var g = new Game();
        var p = g.Port;
        var q = g.Ask();
        Func<string, string>[] bad = {
            null, id => null, id => id == Tree ? null : Label(id), id => "  ", id => id,
            id => g.Actor, id => id == Tree ? " same " : "SAME", id => "line\nbreak",
            id => new string('x', 121), id => "\ud800", id => throw new InvalidOperationException()
        };
        foreach (var label in bad)
            Need(p.BeginReview(q, 2, PublicText, "en", label) == null && p.Pending == q,
                "missing, private, duplicate, malformed or failed release");
        Need(p.BeginReview(q, 2, "", "en", Label) == null &&
            p.BeginReview(q, 2, g.Actor, "en", Label) == null &&
            p.BeginReview(q, 2, "hidden\nline", "en", Label) == null &&
            p.BeginReview(q, 2, PublicText, "bad lang", Label) == null &&
            p.BeginReview(q, 2, PublicText, "en", Label, 10001) == null && p.Pending == q,
            "public question, language and deadline validation");
        var r = g.Begin(q);
        Need(p.BeginReview(q, 2, PublicText, "en", Label) == null, "cannot duplicate an active job");
        var answer = Wait(p.QueryAsync(r, null, 3));
        Need(p.Finish(r, answer, 4) == -1 && p.Pending == q && p.Select(q, Tree, 5).TargetId == Red,
            "missing transport has manual fallback");
        p.Stop();
    }

    static void Supersession()
    {
        var g = new Game();
        var p = g.Port;
        var first = g.Ask();
        var old = g.Begin(first);
        var slow = new Fake {Answer = null};
        var work = p.QueryAsync(old, slow, 3);
        Need(slow.Started.Wait(2000) && p.Finish(old, Reply(old), 3) == -1, "premature completion");
        var second = g.Ask(4);
        var current = g.Begin(second, 5);
        Need(slow.Token.IsCancellationRequested && old.Id != current.Id && first != second, "new input cancels");
        var answer = Wait(p.QueryAsync(current, new Fake(), 6));
        slow.Gate.TrySetResult(Reply(old));
        var late = Wait(work);
        Need(p.Finish(old, late, 7) == -1 && p.Finish(current, late, 7) == -1 &&
            p.Select(first, Tree, 7).Route == "stale" && p.Finish(current, answer, 7) == 1 &&
            p.Pending == second, "stale work leaves the new question live");
        p.Stop();
        for (int mode = 0; mode < 3; mode++)
        {
            g = new Game();
            p = g.Port;
            var q = g.Ask();
            var r = g.Begin(q);
            slow = new Fake {Answer = null};
            work = p.QueryAsync(r, slow, 3);
            Need(slow.Started.Wait(2000), "in flight");
            ReferencePort.View selected = null;
            if (mode == 0) p.Stop();
            else if (mode == 1) selected = p.Select(q, Bench, 4);
            else Need(p.Ask("Stop!", 4).Route == "cancel", "withdrawal");
            slow.Gate.TrySetResult(Reply(r));
            Need(slow.Token.IsCancellationRequested && p.Finish(r, Wait(work), 5) == -1 &&
                p.Pending == selected && (mode != 1 || selected.TargetId == Blue) && g.Writes == 0,
                "stop, edit or player selection wins");
            p.Stop();
        }
    }

    static void ChangedObservation()
    {
        Action<Game>[] changes = {
            g => g.Generation++, g => g.TreeX += 0.1, g => g.Actor = "someone_else",
            g => g.Revision++, g => g.Observed++, g => g.Expires++, g => g.Single = true,
            g => g.World.Reset(2), g => g.ThrowOnRead = true, g => g.Reading = g.Port.Stop
        };
        foreach (var change in changes)
        {
            var g = new Game();
            var q = g.Ask();
            var r = g.Begin(q);
            var answer = Local(g.Port, r);
            change(g);
            Need(g.Port.Finish(r, answer, 4) == -1 && g.Port.Pending == null && g.Writes == 0,
                "changed observation, epoch or interrupted read");
        }
        foreach (long tick in new long[] {2, 200})
        {
            var g = new Game();
            var r = g.Begin(g.Ask());
            Need(g.Port.Finish(r, Local(g.Port, r), tick) == -1 && g.Port.Pending == null,
                "rollback and half-open expiry");
        }
        var before = new Game();
        var view = before.Ask();
        Need(before.Port.BeginReview(view, 2, PublicText, "en", id => {
            before.Generation++;
            return Label(id);
        }) == null && before.Port.Pending == null, "observation changed during release");
        var dispatch = new Game();
        var req = dispatch.Begin(dispatch.Ask());
        dispatch.Generation++;
        var client = new Fake();
        Need(Wait(dispatch.Port.QueryAsync(req, client, 3)) == null && client.Calls == 0 &&
            dispatch.Port.Pending == null, "stale before dispatch");
        var nested = new Game();
        var top = nested.Ask();
        Need(nested.Port.BeginReview(top, 2, PublicText, "en", id => {
            nested.Port.Ask(Input, 2);
            return Label(id);
        }) == null && nested.Port.Pending == null, "nested input interrupts release");
    }

    static void RejectionsAndRetry()
    {
        var rejected = new Game();
        var q0 = rejected.Ask();
        var invalid = rejected.Begin(q0);
        var copy = new ReviewRequest(invalid.Id, invalid.Revision, invalid.Text, invalid.Lang,
            invalid.DeadlineMs, invalid.Choices.ToArray());
        var unused = new Fake();
        Need(Wait(rejected.Port.DecideAsync(invalid, new[] {Vote(copy, "foreign")}, 3, unused)) == null &&
            !rejected.Port.AwaitingReview && Wait(rejected.Port.QueryAsync(invalid, unused, 3)) == null &&
            unused.Calls == 0 && rejected.Port.Pending == q0, "invalid vote retires without contact");
        var unusedJob = new Game();
        var q1 = unusedJob.Ask();
        var expired = unusedJob.Begin(q1, deadline: 10);
        Thread.Sleep(30);
        Need(unusedJob.Port.Expire(3) && !unusedJob.Port.AwaitingReview && !unusedJob.Port.Expire(4) &&
            Wait(unusedJob.Port.QueryAsync(expired, unused, 4)) == null && unused.Calls == 0 &&
            unusedJob.Port.Pending == q1 && unusedJob.Port.Select(q1, Tree, 5).TargetId == Red,
            "expire an abandoned job, keep the manual question");
        unusedJob.Port.Stop();
        Func<ReviewRequest, ReviewReply>[] failures = {
            r => new ReviewReply(Guid.NewGuid().ToString("N"), r.Revision, "preview", "c1", "gguf", "ok"),
            r => new ReviewReply(r.Id, r.Revision + 1, "preview", "c1", "gguf", "ok"),
            r => Reply(r, "c0"), r => Reply(r, "c3"), r => Reply(r, "c01"), r => Reply(r, "c2 "),
            r => Reply(r, "c2", "ensemble"), r => Reply(r, "c2", "local"),
            r => Reply(r, "c2", "unknown"), r => Reply(r, "c2", "gguf", "preview", "invalid"),
            r => Reply(r, null, "gguf", "clarify"), r => Reply(r, null, "local", "abstain", "timeout"),
            r => null, r => throw new InvalidOperationException("Offline")
        };
        foreach (var fail in failures)
        {
            var g = new Game();
            var p = g.Port;
            var q = g.Ask();
            var r = g.Begin(q);
            var client = new Fake {Answer = fail};
            var failed = Wait(p.QueryAsync(r, client, 3));
            Need(p.Finish(r, failed, 4) == -1 && p.Pending == q && !p.Running && g.Writes == 0 &&
                p.BeginReview(q, 4, PublicText, "en", Label) == null && client.Calls == 1, "failed answer stays manual");
            var retry = g.Ask(5);
            var next = g.Begin(retry, 6);
            Need(p.Finish(next, Local(p, next, 7), 8) == 1 && p.Pending == retry, "retry with a new question");
            p.Stop();
        }
        var timeout = new Game();
        var question = timeout.Ask();
        var timed = timeout.Begin(question, deadline: 30);
        var slow = new Fake {Answer = null};
        var result = Wait(timeout.Port.QueryAsync(timed, slow, 3));
        slow.Gate.TrySetResult(Reply(timed));
        Need(timeout.Port.Finish(timed, result, 4) == -1 && timeout.Port.Pending == question &&
            timeout.Port.Select(question, Bench, 5).TargetId == Blue, "real timeout preserves manual choice");
        timeout.Port.Stop();
    }

    // A second actor can advance the same world without changing the epoch,
    // the question or its observation. The tick is stale even if our port has
    // never seen that newer tick. Re-entering the host can also advance time.
    static void SharedClock()
    {
        var failures = new List<string>();
        foreach (var stage in new[] { "ask_read", "select_read", "begin", "begin_read", "label",
                                      "dispatch", "dispatch_read", "expire", "finish", "finish_read", "same_tick" })
        {
            var g = new Game();
            var p = g.Port;
            if (stage == "ask_read")
            {
                g.Reading = () => g.World.Advance(5);
                if (p.Ask(Input, 1).Route != "stale" || p.Pending != null) failures.Add(stage);
                p.Stop();
                continue;
            }
            if (stage == "select_read") g.TreeX = 5;
            var q = g.Ask();
            var transport = new Fake();
            bool ok;
            if (stage == "select_read")
            {
                g.Reading = () => g.World.Advance(5);
                ok = p.Select(q, Tree, 2).Route == "stale";
            }
            else if (stage == "begin" || stage == "begin_read" || stage == "label")
            {
                int calls = 0;
                if (stage == "begin") g.World.Advance(5);
                if (stage == "begin_read") g.Reading = () => g.World.Advance(5);
                var request = p.BeginReview(q, 2, PublicText, "en", id => {
                    ++calls;
                    g.World.Advance(5);
                    return Label(id);
                });
                ok = request == null && (stage == "label" || calls == 0);
            }
            else
            {
                var r = g.Begin(q);
                if (stage == "dispatch" || stage == "dispatch_read")
                {
                    if (stage == "dispatch_read") g.Reading = () => g.World.Advance(5);
                    else g.World.Advance(5);
                    ok = Wait(p.QueryAsync(r, transport, 3)) == null;
                }
                else if (stage == "expire")
                {
                    g.World.Advance(5);
                    ok = p.Expire(3);
                }
                else
                {
                    var reply = Local(p, r);
                    if (stage == "finish_read") g.Reading = () => g.World.Advance(5);
                    else g.World.Advance(stage == "same_tick" ? 4 : 5);
                    int row = p.Finish(r, reply, 4);
                    ok = row == (stage == "same_tick" ? 1 : -1);
                }
            }
            if (!ok || p.Pending != (stage == "same_tick" ? q : null) || p.AwaitingReview ||
                p.Running || g.Writes != 0 || g.Guards != 0 || transport.Calls != 0) failures.Add(stage);
            p.Stop();
        }
        foreach (var phase in new[] { "before", "callback", "same" })
        {
            var g = new Game(plain: true) { TreeX = 5 };
            var p = g.Plain;
            var original = p.Ask(Input, 1);
            Need(original.Reason == "which_reference", "plain initial question");
            if (phase == "callback") g.Reading = () => g.World.Advance(5);
            else g.World.Advance(phase == "same" ? 2 : 5);
            var next = p.Select(original, Tree, 2);
            bool ok = phase == "same" ? next.Reason == "which_object" && p.Pending == next :
                next.Route == "stale" && p.Pending == null;
            if (!ok || p.Running || g.Writes != 0 || g.Guards != 0)
                failures.Add("plain_" + phase + "_" + next.Reason);
            p.Stop();
        }
        Need(failures.Count == 0, "shared world advanced: " + string.Join(", ", failures));
    }

    static void PollVisibleQuestion()
    {
        var failures = new List<string>();
        foreach (string state in new[] { "finished", "timed_out" })
        foreach (string change in new[] { "unchanged", "expires", "moved", "replaced", "edited", "permissions",
                                          "epoch", "clock", "interrupt", "superseded", "second_question" })
        {
            var g = new Game();
            if (change == "second_question") g.TreeX = 5;
            var p = g.Port;
            var q = g.Ask();
            if (change == "second_question")
            {
                q = p.Select(q, Tree, 2);
                Need(q.Reason == "which_object", "follow-up question for polling");
            }
            bool ready = state == "finished";
            var r = g.Begin(q, deadline: ready ? 3000 : 1);
            var client = new Fake();
            if (ready) Need(p.Finish(r, Wait(p.QueryAsync(r, client, 3)), 4) == 1, "show one hint");
            else
            {
                Thread.Sleep(5);
                Need(p.Expire(4) && p.Pending == q, "wall timeout preserves question");
            }
            if (change == "unchanged")
            {
                int reads = 0;
                g.Reading = () => ++reads;
                for (int tick = 5; tick < 10; ++tick)
                    Need(!p.Expire(tick) && p.Pending == q && !p.AwaitingReview, "keep manual choice");
                int samples = reads;
                if (p.Select(q, Tree, 10).TargetId != Red || samples != 5) failures.Add(state + "/manual");
                reads = 0;
                Need(!p.Expire(11) && reads == 0, "never poll a preview");
            }
            else if (change == "superseded")
            {
                var fresh = g.Ask(5);
                Need(p.Finish(r, Reply(r), 6) == -1 && !p.Expire(6) && p.Pending == fresh, "new question survives");
            }
            else
            {
                long tick = 5;
                switch (change)
                {
                    case "expires": tick = g.Expires; break;
                    case "moved": g.TreeX += 0.5; break;
                    case "replaced": g.Generation++; break;
                    case "edited": g.Revision++; break;
                    case "permissions": g.Revoke = true; break;
                    case "epoch": g.World.Reset(2); break;
                    case "clock": g.Reading = () => g.World.Advance(7); break;
                    case "interrupt": g.Reading = p.Stop; break;
                    case "second_question": g.Single = true; break;
                }
                if (!p.Expire(tick) || p.Pending != null || p.Expire(tick) ||
                    p.Select(q, Tree, tick).Route != "stale") failures.Add(state + "/" + change);
            }
            Need(client.Calls == (ready ? 1 : 0) && !p.AwaitingReview && !p.Running &&
                 g.Writes == 0 && g.Guards == 0, "poll is local and has no authority");
            p.Stop();
        }
        Need(failures.Count == 0, "visible question: " + string.Join(", ", failures));
    }

    static void ChainAndAuthority()
    {
        var chain = new Game { TreeX = 5 };
        var a = chain.Ask();
        var ar = chain.Begin(a);
        var held = Local(chain.Port, ar);
        var b = chain.Port.Select(a, Tree, 4);
        Need(b.Reason == "which_object" && b.Options.Count == 2 && b != a, "second real question");
        var br = chain.Begin(b, 5);
        Need(chain.Port.Finish(ar, held, 6) == -1 && chain.Port.Finish(br, Local(chain.Port, br, 7), 8) == 1 &&
            chain.Port.Pending == b && chain.Writes == 0, "independent job on second question");
        chain.Port.Stop();
        for (int mode = 0; mode < 4; mode++)
        {
            var g = new Game { Deny = mode == 0, StopOnCheck = mode == 1, LostAck = mode == 3 };
            var p = g.Port;
            var q = g.Ask();
            var r = g.Begin(q);
            Need(p.Finish(r, Local(p, r), 4) == 1, "hint before authority check");
            var v = p.Select(q, Tree, 5);
            Need(p.Confirm(v, 6) == (mode >= 2) && g.Writes == 0, "authority and reentrant stop");
            if (mode == 2) g.Deny = true;
            Need(!p.Settle(v, 7) && !p.Settle(v, 8) && !p.Running && p.Pending == null &&
                g.Writes == (mode == 3 ? 1 : 0), "revocation or lost acknowledgement, no automatic retry");
        }
    }

    // Only --local opts into this probe. The marker lets us cancel after dispatch
    // even if the broker responds before the next game-thread poll.
    sealed class StartMarker : IReviewTransport
    {
        readonly IReviewTransport client;
        public readonly ManualResetEventSlim Started = new ManualResetEventSlim(false);
        public StartMarker(IReviewTransport client) { this.client = client; }
        public Task<ReviewReply> ReviewAsync(ReviewRequest request, CancellationToken token)
        {
            var work = client.ReviewAsync(request, token);
            Started.Set();
            return work;
        }
    }

    static int Native()
    {
        // The first three rows are questions. The pinned review broker deliberately
        // withholds questions before inference. Keep them as controls, never rewrite
        // a live player's question into a request to force an answer.
        string[] messages = {
            "I pointed at the wooden seat. Which marker did I mean?",
            "Of the two tied canopies, I meant the crimson canopy. Which one?",
            "Which one did I mean?",
            "Use the wooden seat as the landmark.",
            "Hand me the crimson canopy.",
            "Pick a landmark for me.",
            "Use the potted fern as the landmark."
        };
        using (var client = new LoopbackReviewClient(
            int.Parse(Environment.GetEnvironmentVariable("GAMECUE_BRIDGE_PORT"), CultureInfo.InvariantCulture),
            Environment.GetEnvironmentVariable("GAMECUE_BRIDGE_TOKEN")))
        {
            var marker = new StartMarker(client);
            for (int i = 0; i < messages.Length; i++)
            {
                bool cancel = i == 6;
                var g = (i == 1 || i == 4) ? new Game {Single = true, TreeX = 5} : new Game();
                var p = g.Port;
                var q = g.Ask();
                var r = p.BeginReview(q, 2, messages[i], "en", Label, 10000);
                Need(r != null, "native release");
                var clock = Stopwatch.StartNew();
                var work = p.QueryAsync(r, cancel ? (IReviewTransport)marker : client, 3);
                if (cancel)
                {
                    Need(marker.Started.Wait(5000), "broker dispatch");
                    Need(!work.IsCompleted, "native in flight");
                    p.Stop();
                }
                Need(work.Wait(15000), "native timeout bound");
                var answer = work.GetAwaiter().GetResult();
                int row = p.Finish(r, answer, 4);
                long ms = clock.ElapsedMilliseconds;
                Need(!p.AwaitingReview && !p.Running && !p.Confirm(q, 5) && !p.Settle(q, 5) &&
                    g.Guards == 0 && g.Writes == 0 && p.Pending == (cancel ? null : q), "display only");
                Need(row >= -1 && row < q.Options.Count && p.Finish(r, answer, 5) == -1, "bounded one-shot hint");
                if (cancel || i < 3) Need(row == -1, "suppress cancelled or interrogative input");
                int expected = (i == 3 || i == 4) ? q.Options.ToList().IndexOf(i == 3 ? Bench : Red) : -1;
                if (i == 3 || i == 4) Need(expected >= 0, "labeled option");
                string kind = cancel ? "cancelled" : answer?.Source == "gguf" ? answer.Decision : "unavailable";
                Need(kind == "cancelled" || kind == "abstain" || kind == "clarify" ||
                     kind == "preview" || kind == "unavailable", "known decision");
                Console.WriteLine(string.Format(CultureInfo.InvariantCulture,
                    "REFERENCE_ADVICE_NATIVE {{\"cancel\":{0},\"expected\":{1}," +
                    "\"kind\":\"{2}\",\"latency_ms\":{3},\"suggested\":{4}}}",
                    cancel ? "true" : "false", expected, kind, ms, row));
                p.Stop();
            }
        }
        return 0;
    }

    public static int Main(string[] args)
    {
        bool native = args.Contains("--local");
        try
        {
            model = new SpeechHead(File.ReadAllBytes(args.FirstOrDefault(a => a != "--local") ?? "speech.bin"));
            if (native) return Native();
            LocalAndManual();
            PublicWire();
            DisabledAndPrivate();
            Supersession();
            ChangedObservation();
            SharedClock();
            PollVisibleQuestion();
            RejectionsAndRetry();
            ChainAndAuthority();
            Console.WriteLine("REFERENCE_ADVICE_CS_OK " + checks);
            return 0;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(native ? "REFERENCE_ADVICE_NATIVE {\"error\":true}" :
                "Reference advice failed after " + checks + " checks. " + error.Message);
            return 1;
        }
    }
}
