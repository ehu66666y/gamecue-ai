using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using LSM.GameAI;

// Run under Unity's Mono without the editor, a model, or a scene.
internal static class ScopedSmoke
{
    static int count;
    static readonly string[] Pair = { "ruby", "ocean" };

    static void Check(bool valid, string message)
    {
        if (!valid) throw new InvalidOperationException(message);
        count++;
    }

    static ObservedItem Item(string id, string verb, long generation, float distance, params string[] names) =>
        new ObservedItem(id, generation, names[0], new[] { verb }, Array.Empty<string>(), names, distance);

    static TurnContext Room(long revision = 1, long generation = 1, bool swap = false, bool tie = false,
        bool unknown = false, string actor = "mei")
    {
        var items = new[]
        {
            Item("ruby", "bring", generation, swap ? 1 : 4, "red", "红"),
            Item("ocean", "bring", 1, swap || tie ? 4 : 1, "blue", "蓝"),
            Item("exit", "visit", 2, 3, "door", "门"),
            Item("hearth", "light", 3, 4, "stove", "炉")
        };
        return new TurnContext(actor, revision, items, unknown ? null : new Dictionary<string, float>
        {
            ["ruby"] = swap ? 4 : 1, ["ocean"] = swap ? 1 : 4
        });
    }

    static SideDialogue Dialogue() => new SideDialogue(new DialogueCatalog
    {
        version = 1, fallback = new[] { "Not in this scene." }, choices = Array.Empty<DialogueOption>(),
        stops = new[] { "cancel" }, uncertain = new[] { "maybe" },
        facts = new[]
        {
            new DialogueFact
            {
                id = "meal", labels = new[] { "breakfast" }, phrases = new[] { "morning menu", "what's for breakfast" },
                anchors = new[] { "breakfast", "早餐" }, exclude = Array.Empty<string>(),
                answers = new[] { "Porridge." }
            }
        }
    });

    static void Routing()
    {
        var room = Room();
        var session = new InteractionSession(1);
        var turns = new ScopedTurns(session, TurnPolicy.Scoped, Dialogue());
        var first = turns.Begin(room, 1, "bring", Pair);
        Check(first.Route == "clarify" && !first.CanConfirm, "Offer");
        var aside = turns.Ask("What's for breakfast?", room, 2);
        Check(aside.Route == "aside" && aside.Fact == "meal" && aside.Text == "Porridge." &&
            aside.Token == first.Token && !aside.CanConfirm, "Aside retains the original offer");
        Check(turns.Ask("他说明天拿红伞", room, 3).Route == "none", "Reported speech");
        Check(turns.Ask("Last time I picked blue", room, 4).Route == "none", "Memory");
        Check(turns.Ask("红色，不对，拿蓝色", room, 5).TargetId == "ocean", "Mandarin repair");
        var before = turns.Current;
        var after = turns.Ask("blue, actually bring red to me", room, 6);
        Check(after.TargetId == "ruby" && after.CanConfirm && !before.CanConfirm, "English repair");
        Check(!turns.Confirm(before, room, 6, _ => ""), "No duplicate or stale receipt");
        Check(turns.Ask("别拿那把蓝色的", room, 7).Route == "cancel", "Explicit withdrawal");
        Check(!turns.Confirm(after, room, 7, _ => ""), "Revoked preview");
        Check(turns.Ask("go to the door", room, 8).TargetId == "exit", "New task after withdrawal");
        Check(turns.Ask("open the door", room, 9).Route == "clarify" && !turns.Current.CanConfirm,
              "Opening requires a separate verb");
        Check(turns.Ask("帮我点燃炉子", room, 10).TargetId == "hearth", "Switch to stove");
        Check(turns.Ask("don't light the stove", room, 11).Route == "cancel", "Negative action");
        turns.Begin(room, 12, "bring", new[] { "ruby" });
        Check(!turns.Ask("bring blue", room, 13).CanConfirm, "Do not expand a restricted offer");
        turns.Begin(room, 14, "bring", Pair);
        Check(turns.Ask("not blue", room, 15).Route == "clarify", "Negation is not an implicit choice");
        Check(turns.Ask("bring the one closest to you", room, 16).TargetId == "ocean", "Actor origin");
        Check(turns.Ask("把离我近的递给我", room, 17).TargetId == "ruby", "Player origin");
        Check(turns.Ask("farthest from me", room, 18).TargetId == "ocean", "Far reference");
        Check(turns.Ask("你顺手拿一把给我", room, 19).TargetId == "ocean", "Scoped effort");
        Check(turns.Ask("if convenient give me that one", room, 20).Route == "clarify", "Politeness");
        Check(turns.Ask("blue or red", room, 21).Route == "clarify", "Ambiguous choice");
        var swapped = Room(swap: true);
        turns.Begin(swapped, 22, "bring", Pair);
        Check(turns.Ask("Easiest to reach", swapped, 23).Route == "clarify", "Ambiguous effort without review");
        Check(turns.Ask("Easiest for you to reach", swapped, 23).TargetId == "ruby", "Layout swap");
        turns.Begin(Room(tie: true), 24, "bring", Pair);
        Check(turns.Ask("near you", Room(tie: true), 25).Route == "clarify", "Distance tie");
        turns.Begin(Room(unknown: true), 26, "bring", Pair);
        Check(!turns.Ask("near me", Room(unknown: true), 27).CanConfirm, "Missing player distances");
        turns.Begin(room, 27, "bring", Pair);
        Check(!turns.Ask("Should I switch to blue?", room, 27).CanConfirm, "Question about a correction");
        Check(turns.Ask("Don't switch to red", room, 27).Route == "cancel", "Negated correction");
        turns.Begin(room, 27, "bring", Pair);
        Check(turns.Ask("别换成蓝的", room, 27).Route == "cancel", "Negated Mandarin correction");
        turns.Invalidate();
        var standard = new ScopedTurns(session);
        standard.Begin(room, 28, "bring", Pair);
        Check(!standard.Ask("Easiest to reach", room, 29).CanConfirm, "Standard avoids indirect effort");
        standard.Invalidate();
    }

    static void CompanionLifecycle()
    {
        // Use the component's IDs and the same frame for consecutive button presses.
        var red = Item("red", "bring", 1, 5, "red", "scarlet", "红", "红色");
        var blue = Item("blue", "bring", 1, 2, "blue", "蓝", "蓝色");
        var room = new TurnContext("mei", 1, new[]
        {
            red, blue, Item("door", "visit", 1, 4, "door", "门口"), Item("stove", "light", 1, 6, "stove", "炉")
        }, new Dictionary<string, float> { ["red"] = 2, ["blue"] = 5 });
        string[] ids = { "red", "blue" };
        var turns = new ScopedTurns(new InteractionSession(1), TurnPolicy.Scoped);
        turns.Begin(room, 7, "bring", ids);
        var original = turns.Ask("Red", room, 7);
        Check(original.CanConfirm && original.TargetId == "red", "Scene initial choice");
        var changed = turns.Ask("Red, wait, switch to blue", room, 7);
        Check(changed.CanConfirm && changed.TargetId == "blue" && changed.Token != original.Token,
              "Scene same-frame correction");
        Check(!turns.Confirm(original, room, 7, _ => ""), "Old button cannot confirm a new choice");
        turns.Invalidate();
        Check(turns.Current == null && !changed.CanConfirm && !turns.Confirm(changed, room, 7, _ => ""),
              "Stop revoked the preview");

        var standard = new ScopedTurns(new InteractionSession(2), TurnPolicy.Standard);
        standard.Begin(room, 7, "bring", ids);
        var active = standard.Ask("Red", room, 7);
        Check(!standard.Confirm(changed, room, 7, _ => ""), "Cross-mode ticket");
        Check(standard.Confirm(active, room, 7, _ => "") && !standard.Confirm(active, room, 7, _ => ""),
              "Only one confirm");
        int countApplied = 0;
        Check(standard.Settle(active, room, 7, _ => "", t => t.Target.Id == "red" && ++countApplied == 1) &&
              countApplied == 1 && active.Route == "succeeded", "Host completion");

        standard.Begin(room, 8, "bring", ids);
        var ticket = standard.Ask("blue", room, 8);
        var disabled = new TurnContext("mei", 2, new[] { red });
        Check(standard.Poll(disabled, 8).Route == "stale" && !standard.Confirm(ticket, disabled, 8, _ => ""),
              "Hidden object invalidates preview");
        standard.Begin(disabled, 9, "bring", new[] { "red" });
        Check(!standard.Ask("Bring blue", disabled, 9).CanConfirm, "No replacement for hidden pickup");
        standard.Begin(room, 10, "bring", ids);
        ticket = standard.Ask("red", room, 10);
        Check(standard.Poll(room, 310).Route == "stale" && !ticket.CanConfirm, "Default TTL");
        standard.Begin(room, 311, "bring", ids);
        ticket = standard.Ask("red", room, 311);
        Check(standard.Confirm(ticket, room, 311, _ => ""), "Running before scene change");
        standard.Invalidate();
        Check(!standard.Settle(ticket, room, 311, _ => "", _ => ++countApplied > 0) && countApplied == 1,
              "No completion after scene teardown");
    }

    static void Receipts()
    {
        var session = new InteractionSession(1);
        var turns = new ScopedTurns(session, TurnPolicy.Scoped, ttl: 5);
        var room = Room();
        ScopedTurn Preview(int tick)
        {
            turns.Begin(room, tick, "bring", Pair);
            return turns.Ask("red", room, tick);
        }
        int applied = 0;
        var ticket = Preview(1);
        Check(!turns.Settle(ticket, room, 1, _ => "", _ => ++applied > 0), "No implicit execution");
        Check(!turns.Confirm(ticket, Room(generation: 2), 2, _ => ""), "Replaced object");
        ticket = Preview(3);
        Check(!turns.Confirm(ticket, Room(revision: 2), 3, _ => ""), "Context revision changed");
        ticket = Preview(4);
        Check(!turns.Confirm(ticket, Room(actor: "other"), 5, _ => ""), "Wrong actor");
        ticket = Preview(6);
        Check(!turns.Confirm(ticket, room, 11, _ => ""), "Simulation deadline");
        ticket = Preview(12);
        Check(!turns.Confirm(ticket, room, 12, _ => "locked") && ticket.Route == "blocked", "Live policy");
        ticket = Preview(13);
        Check(turns.Confirm(ticket, room, 13, _ => "") && ticket.Route == "running", "Explicit confirmation");
        Check(!turns.Settle(ticket, Room(swap: true), 14, _ => "", _ => ++applied > 0), "Movement invalidates");
        ticket = Preview(15);
        Check(turns.Confirm(ticket, room, 15, _ => ""), "New claim");
        Check(!turns.Settle(ticket, room, 15, _ => "wet", _ => ++applied > 0), "Final guard");
        ticket = Preview(16);
        Check(turns.Confirm(ticket, room, 16, _ => ""), "Confirm after failure");
        Check(turns.Settle(ticket, room, 16, _ => "", i => ++applied == 1 && i.Target.Id == "ruby") &&
              ticket.Route == "succeeded", "Host verifies effect");
        Check(!turns.Settle(ticket, room, 17, _ => "", _ => ++applied > 0) && applied == 1, "One effect");
        ticket = Preview(18);
        session.Reset(2);
        Check(!turns.Confirm(ticket, room, 0, _ => ""), "Load invalidates receipts");
    }

    static ScopedTurn Poll(ScopedTurns turns, TurnContext room)
    {
        var time = Stopwatch.StartNew();
        while (turns.Current.Route == "pending" && time.ElapsedMilliseconds < 2500)
        {
            Thread.Sleep(1);
            turns.Poll(room, 1);
        }
        return turns.Current;
    }

    static void Review()
    {
        var room = Room();
        ScopedTurns Pending(Func<TurnReview, CancellationToken, Task<string>> reviewer, int budget = 1000)
        {
            var turns = new ScopedTurns(new InteractionSession(1), TurnPolicy.Scoped, reviewer: reviewer, budgetMs: budget);
            turns.Begin(room, 1, "bring", Pair);
            var ticket = turns.Ask("get the easiest one for you to reach", room, 1);
            Check(ticket.Route == "pending" && ticket.Dispatched && !ticket.CanConfirm, "Dispatch");
            return turns;
        }
        var agreed = Pending((request, _) => Task.FromResult(
            request.Input.Length > 0 && request.Options.Count == 2 && request.Verb == "bring" ? request.SuggestedId : ""));
        var done = Poll(agreed, room);
        Check(done.CanConfirm && done.TargetId == "ocean" && done.Dispatched &&
            done.ElapsedMs >= done.ReturnMs, "Approved proposal and separate latencies");
        var changed = Pending((_, token) => Task.FromResult("ruby"));
        Check(Poll(changed, room).Route == "clarify", "Reviewer cannot redirect");
        var fault = Pending((_, token) => throw new InvalidOperationException("test"));
        Check(Poll(fault, room).Reason == "unavailable", "Provider failure");
        var delayed = new TaskCompletionSource<string>();
        var pending = Pending((_, token) => delayed.Task);
        pending.Ask("stop", room, 1);
        delayed.TrySetResult("ocean");
        Check(pending.Poll(room, 1).Route == "cancel", "Late result after stop");
        var replaced = Pending((_, token) => Task.FromResult("ocean"));
        Check(replaced.Poll(Room(generation: 2), 1).Route == "stale", "Generation after dispatch");
        var late = Pending(async (_, token) => { await Task.Delay(Timeout.Infinite, token); return "ocean"; }, 10);
        Check(Poll(late, room).Route == "timeout" && !late.Current.CanConfirm, "Bounded review");
        var started = new TaskCompletionSource<bool>();
        var finish = new TaskCompletionSource<string>();
        var busy = Pending((_, token) => { started.TrySetResult(true); return finish.Task; });
        Check(started.Task.Wait(1000), "Background probe started");
        var retry = busy.Ask("easiest for you to reach", room, 1);
        Check(retry.Reason == "review_busy" && !retry.Dispatched, "No concurrent reviews for one actor");
        finish.TrySetResult("ocean");
        Check(busy.Poll(room, 1) == retry && !retry.CanConfirm, "Abandoned vote cannot authorize a retry");
    }

#if !NET10_0_OR_GREATER
    static void Main() => Run();
#endif
    public static void Run()
    {
        count = 0;
        Routing();
        CompanionLifecycle();
        Receipts();
        Review();
        Console.WriteLine("Scoped turns: " + count + " managed checks passed.");
    }
}
