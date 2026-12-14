using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using LSM.GameAI;

// Console harness for .NET and the Unity Mono runtime. Only QueryAsync uses a worker.
// In a game, await a query off the frame loop and resume on the game thread for Finish.
sealed class ReviewBridge
{
    const string Actor = "porter", Door = "rack.17", Window = "rack.42";
    const string Request = "Please bring me the umbrella by the window.";
    const string Ambiguous = "帮我拿把伞。";
    const int Deadline = 10000;
    readonly Perception eyes = new Perception(Actor, 1);
    readonly ReviewCoordinator stream;
    readonly LoopbackReviewClient client;
    readonly List<string> trace = new List<string>();
    int checks, queries, effects, guards, sequence, generation = 1;
    bool permitted = true;

    ReviewBridge(LoopbackReviewClient client)
    {
        this.client = client;
        var verbs = new Dictionary<string, string[]> { { "bring", new[] { "bring", "拿" } } };
        stream = new ReviewCoordinator(new InteractionSession(1), eyes, verbs, enableReview: true);
    }

    void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException("Bridge check failed: " + label);
        ++checks;
    }

    // The two observations share their search name. The host knows more descriptive public labels.
    PerceptionFrame Sample(bool reverse = false)
    {
        var names = new[] { "umbrella", "伞" };
        var verbs = new[] { "bring" };
        var tags = new[] { "physical" };
        var items = new[]
        {
            new ObservedItem(Door, 1, "Blue canopy", verbs, tags, names, 1),
            new ObservedItem(Window, generation, "Green canopy", verbs, tags, names, 1)
        };
        if (reverse) Array.Reverse(items);
        var sight = items.Select(item => Percept.Sight(item)).ToArray();
        ++sequence;
        var frame = eyes.Sample(Actor, 1, 17, sequence, sequence, sight, items);
        Check(frame.Valid && frame.Items.Select(x => x.Id).SequenceEqual(items.Select(x => x.Id)),
              "fresh observation in requested sensor order");
        return frame;
    }

    ReviewJob Start(bool reverseRank = false, bool unclear = false)
    {
        string text = unclear ? Ambiguous : Request;
        var frame = Sample();
        var local = stream.Ask(text, frame);
        Check(local.Route == "clarify" && local.Reason == "ambiguous" && !local.CanConfirm &&
              stream.CandidateIds.SequenceEqual(new[] { Door, Window }), "two eligible local targets");
        var ranked = new[]
        {
            new ReviewOption(Door, unclear ? "拿靠门的雨伞" : "Get the umbrella by the door"),
            new ReviewOption(Window, unclear ? "拿靠窗的雨伞" : "Get the umbrella by the window")
        };
        if (reverseRank) Array.Reverse(ranked);
        var job = stream.BeginReview(local, frame, text, unclear ? "zh-Hans" : "en", ranked, Deadline);
        Check(job != null && stream.AwaitingReview && stream.Current.Route == "review" &&
              !stream.Current.CanConfirm && stream.Current.Token == "", "pending without a ticket");
        ++queries;
        Check(job.Request.Text == text && job.Request.Revision == queries &&
              job.Request.Choices.Count == 2, "fresh wire revision");
        for (int i = 0; i < 2; i++)
        {
            var choice = job.Request.Choices[i];
            Check(choice.Kind == "bring" && choice.Rank == i + 1 && choice.Id == (i == 0 ? "c1" : "c2") &&
                  choice.Label == ranked[i].PublicLabel, "public aliases and labels");
        }
        return job;
    }

    static ReviewReply Wait(Task<ReviewReply> task)
    {
        if (!task.Wait(Deadline + 2000)) throw new TimeoutException("Review wait expired.");
        return task.GetAwaiter().GetResult();
    }

    void Expect(ReviewJob job, ReviewReply reply, string source, string reason, string decision, string id = null)
    {
        Check(reply.Id == job.Request.Id && reply.Revision == job.Request.Revision &&
              reply.Source == source && reply.Reason == reason && reply.Decision == decision &&
              reply.ChoiceId == id, "correlated " + source + "/" + reason + "/" + decision);
    }

    string Guard(Interaction command)
    {
        ++guards;
        return command.Actor == Actor && command.Verb == "bring" && command.Target.Id == Window &&
               command.Target.Generation == generation && permitted ? "" : "permission_changed";
    }

    bool Apply(Interaction command)
    {
        ++effects;
        return command.Target.Id == Window && command.Target.Generation == generation && permitted;
    }

    void NoPreview(bool disabled)
    {
        var job = Start(unclear: !disabled);
        var reply = Wait(job.QueryAsync(client));
        if (disabled) Expect(job, reply, "local", "disabled", "abstain");
        else Expect(job, reply, "gguf", "ok", "clarify");
        var turn = stream.Finish(job, reply, Sample(true));
        Check(turn.Route == "clarify" && turn.Reason == (disabled ? "disabled" : "clarify") &&
              !turn.CanConfirm && turn.Token == "" && !stream.AwaitingReview, "clarification only");
        Check(!stream.Confirm(turn, Sample(), Guard) && !stream.Settle(turn, Sample(), Guard, Apply) &&
              effects == 0 && guards == 0, "no effects without a preview");
        trace.Add(turn.Reason);
    }

    void Reviewed(bool reverseRank = false, bool replace = false, bool deny = false)
    {
        int before = effects, previousGuards = guards;
        var job = Start(reverseRank);
        var reply = Wait(job.QueryAsync(client));
        Expect(job, reply, "gguf", "ok", "preview", reverseRank ? "c1" : "c2");
        Check(stream.AwaitingReview && !stream.Current.CanConfirm && effects == before, "advice alone is inert");
        if (replace) ++generation; // Same actor, revision and visible ID, but a different incarnation.
        var turn = stream.Finish(job, reply, Sample(true));
        Check(!stream.AwaitingReview && stream.Finish(job, reply, Sample()) == null && stream.Current == turn,
              "consume exactly once");
        if (replace)
        {
            Check(turn.Route == "stale" && !turn.CanConfirm && !stream.Confirm(turn, Sample(), Guard) &&
                  !stream.Settle(turn, Sample(), Guard, Apply) && effects == before && guards == previousGuards,
                  "replacement invalidates a real answer");
            trace.Add(reply.ChoiceId + "-" + turn.Route);
            return;
        }
        Check(turn.CanConfirm && turn.Reason == "reviewed" && turn.TargetId == Window &&
              turn.Verb == "bring" && turn.Token.Length != 0, "private binding despite reordered observations");
        Check(!stream.Settle(turn, Sample(), Guard, Apply) && effects == before, "no implicit consent");
        Check(stream.Confirm(turn, Sample(), Guard) && turn.Route == "running" && effects == before,
              "explicit player confirmation");
        permitted = !deny;
        bool done = stream.Settle(turn, Sample(true), Guard, Apply);
        permitted = true;
        Check(done != deny && turn.Route == (deny ? "failed" : "succeeded") &&
              (!deny || turn.Reason == "permission_changed"), "authority rechecked at settlement");
        Check(!stream.Settle(turn, Sample(), Guard, Apply) && guards == previousGuards + 2 &&
              effects == before + (deny ? 0 : 1), "only one permitted effect");
        trace.Add(reply.ChoiceId + "-" + turn.Route);
    }

    void ManualStop()
    {
        int before = effects, previousGuards = guards;
        var job = Start();
        var pending = job.QueryAsync(client);
        Check(!pending.Wait(90), "manual stop during active review");
        var stop = stream.Ask("stop", Sample());
        Check(stop.Route == "cancel" && job.Cancellation.IsCancellationRequested && !stream.AwaitingReview,
              "manual stop retires the job");
        var cancelled = Wait(pending);
        Expect(job, cancelled, "local", "cancelled", "abstain");
        Check(stream.Finish(job, cancelled, Sample()) == null && stream.Current == stop &&
              !stream.Confirm(stop, Sample(), Guard) && !stream.Settle(stop, Sample(), Guard, Apply) &&
              effects == before && guards == previousGuards, "cancelled response cannot replace manual input");
        // Test-only receipt probe. A replay response proves the original reached this broker.
        var proof = Wait(client.ReviewAsync(job.Request));
        Expect(job, proof, "local", "replay", "abstain");
        trace.Add(stop.Route + "-" + proof.Reason);
    }

    void Run(string mode)
    {
        Check(mode == "disabled" || mode == "native", "test mode");
        NoPreview(mode == "disabled");
        if (mode == "native")
        {
            Reviewed();
            Reviewed(reverseRank: true);
            Reviewed(replace: true);
            Reviewed(deny: true);
            ManualStop();
        }
        Console.WriteLine($"GAMECUE_REVIEW_BRIDGE mode={mode} queries={queries} guards={guards} effects={effects} " +
                          $"checks={checks} trace={string.Join(",", trace)}");
    }

    static void Main()
    {
        string Config(string key) => Environment.GetEnvironmentVariable("GAMECUE_BRIDGE_" + key);
        using var transport = new LoopbackReviewClient(int.Parse(Config("PORT")), Config("TOKEN"));
        new ReviewBridge(transport).Run(Config("MODE"));
    }
}
