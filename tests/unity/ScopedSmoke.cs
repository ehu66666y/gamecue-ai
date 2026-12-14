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

    static void Grounded()
    {
        ScopedTurns.WarmupGrounded();
        TurnContext Layout(bool swap = false, bool blocked = false, bool tied = false)
        {
            var source = Room(swap: swap);
            var x = new Dictionary<string, float> { ["ruby"] = swap ? 2 : -2, ["ocean"] = swap || tied ? -2 : 2 };
            var context = new TurnContext(source.Actor, source.Revision,
                new List<ObservedItem>(source.Items).ToArray(), source.PlayerDistances, x, !blocked);
            x.Clear();
            return context;
        }
        var room = Layout();
        var session = new InteractionSession(1);
        var turns = new ScopedTurns(session, TurnPolicy.Grounded, Dialogue());
        int effects = 0;
        ScopedTurn Ask(string line)
        {
            turns.Begin(room, 1, "bring", Pair);
            var result = turns.Ask(line, room, 1);
            Check(!turns.Settle(result, room, 1, _ => "", _ => ++effects > 0) && effects == 0,
                "No implicit effect for " + line);
            return result;
        }
        void Preview(string line, string id, string verb = "bring")
        {
            var t = Ask(line);
            Check(t.Route == "preview" && t.CanConfirm && t.TargetId == id && t.Verb == verb &&
                !t.Dispatched, "Grounded preview for " + line + " got " + t.Route + "/" + t.Reason);
        }
        Preview("Red, wait, switch to blue", "ocean");
        Preview("红色，不对，拿蓝色", "ocean");
        Preview("不要红的，给我蓝的", "ocean");
        Preview("拿红伞，不要蓝的", "ruby");
        Preview("bring blue instead of red", "ocean");
        Preview("anything but red", "ocean");
        Preview("红伞别拿，另一把给我", "ocean");
        Preview("bring the one closest to you", "ocean");
        Preview("把离我近的递给我", "ruby");
        Preview("farthest from me", "ocean");
        Preview("Easiest to reach", "ocean");
        Preview("the one on the left", "ruby");
        Preview("右边那把", "ocean");
        Preview("领我出去", "exit", "visit");
        Preview("Walk to the door", "exit", "visit");
        Preview("帮我点燃炉子", "hearth", "light");
        Preview("帮我生火", "hearth", "light");
        Preview("帮我取暖", "hearth", "light");
        Preview("带我去门口", "exit", "visit");
        Preview("我刚刚说错了，拿蓝色的", "ocean");
        Preview("not red, bring the one on the right", "ocean");
        Preview("not the one on the right, bring red", "ruby");
        Preview("Light the stove", "hearth", "light");
        foreach (string line in new[] {
            "我可以自己生火", "This fire is warm", "我去门口", "Step away from the door!", "walk to the door and light the stove",
            "open the door", "开门", "open the door, then go outside", "not blue", "not the one on the left",
            "不是离我近的", "这把红色不是我想要的", "他说明天拿红伞", "昨天我选了红伞", "last time I picked blue",
            "He said “stop”", "If I ask you to go outside", "Should I switch to blue?", "Can you see the blue umbrella?",
            "The blue door is broken", "blue skies", "Bring a red shirt", "I like the blue umbrella", "blue or red",
            "the one closest to you and to me", "that one", "both of them please", "red\nblue", "<red>", "",
            "if I clap, go to the door", "我正在生火", "Get me some wood", "取点木柴", "拿点火柴",
            "Does the red umbrella leak?", "The blue umbrella is broken", "Sell the red umbrella",
            "Bring the third red umbrella", "拿离小张最近的红伞", "not red, bring the one on the left",
            "not the one on the left, bring red", "别拿红的，拿离我最近的", "bring red and then light the stove",
            "I was reading “cancel my order”", "give me the umbrella by the door", new string('x', 257)
        })
        {
            var t = Ask(line);
            Check(!t.CanConfirm && !t.Dispatched && t.TargetId == "", "Must abstain for " + line);
        }
        foreach (string line in new[] {
            "等等", "别动", "停下", "别换成蓝的", "算了，我自己来", "先别拿蓝的，算了都不要了", "别拿红伞也别拿蓝伞",
            "I don’t need red or blue", "Never mind, I'll manage.", "cancel", "red, wait", "don't light the stove",
            "Do not continue", "我刚才说“拿蓝伞”，现在取消", "Cancel. I have a blue umbrella", "Not red, not blue",
            "Undo what I just said", "请不要拿红伞和蓝伞", "I said stop"
        })
        {
            var t = Ask(line);
            Check(t.Route == "cancel" && !t.CanConfirm && t.Token == "", "Withdrawal for " + line);
        }
        room = Layout(swap: true);
        Preview("左边", "ocean");
        Preview("closest to you", "ruby");
        Preview("not red, bring the one on the left", "ocean");
        Preview("not the one on the left, bring red", "ruby");
        room = Layout(tied: true);
        Check(!Ask("left").CanConfirm, "Coincident horizontal coordinates");
        room = Layout(blocked: true);
        Check(Ask("Easiest to reach").Reason == "route_blocked", "Distance alone cannot prove accessibility");
        room = Room(unknown: true);
        Check(!Ask("left").CanConfirm && !Ask("closest to me").CanConfirm, "Unknown origin or axis");
        room = Room(tie: true);
        Check(!Ask("closest to you").CanConfirm, "Distance tie");
        room = Layout();
        var old = Ask("red");
        var chat = turns.Ask("What's for breakfast?", room, 1);
        Check(chat.Route == "aside" && chat.Fact == "meal" && chat.Text == "Porridge." && !old.CanConfirm &&
              !turns.Confirm(old, room, 1, _ => ""), "Chat revoked the preview and used authored facts");
        var next = turns.Ask("blue", room, 1);
        Check(next.CanConfirm && next.TargetId == "ocean" && next.Token == chat.Token && next.Token != old.Token,
              "Chat retained the allowed choices only");
        turns.Ask(" ", room, 1);
        Check(!next.CanConfirm && !turns.Confirm(next, room, 1, _ => ""), "Even invalid text revoked the preview");
        var latest = turns.Ask("red", room, 1);
        Check(!turns.Confirm(latest, Layout(tied: true), 1, _ => ""), "Horizontal movement invalidated a ticket");
        turns.Begin(room, 1, "bring", new[] { "ruby" });
        Check(!turns.Ask("anything but red", room, 1).CanConfirm, "Cannot infer an unauthorized alternative");
        Check(turns.Ask("walk to the door", room, 1).TargetId == "exit" &&
            !turns.Ask("bring blue", room, 1).CanConfirm, "Task switch cannot enlarge the original host offer");
        var active = Ask("red");
        Check(turns.Confirm(active, room, 1, _ => "") && !turns.Confirm(active, room, 1, _ => ""), "Confirm once");
        Check(turns.Ask("He said stop", room, 1) == active && active.Route == "running", "Reports do not stop a live job");
        Check(turns.Ask("Don't stop", room, 1) == active && turns.Ask("不要取消", room, 1) == active,
            "A negated withdrawal cannot cancel an active job");
        Check(turns.Ask("stop", room, 1).Route == "cancel" &&
              !turns.Settle(active, room, 1, _ => "", _ => ++effects > 0) && effects == 0, "Withdraw a running job");
        active = Ask("blue");
        Check(turns.Confirm(active, room, 1, _ => "") && turns.Ask("我刚才说“拿蓝伞”，现在取消", room, 1).Route == "cancel" &&
            !turns.Settle(active, room, 1, _ => "", _ => ++effects > 0), "Cancellation after a closing quote");
        active = Ask("red");
        Check(turns.Confirm(active, room, 1, _ => "") && turns.Ask("Do not continue", room, 1).Route == "cancel",
            "Interrupt without a reviewer");
        var walk = Ask("go to the door");
        Check(turns.Ask("blue", room, 1).TargetId == "ocean" && !walk.CanConfirm &&
            !turns.Confirm(walk, room, 1, _ => ""), "A new line restores the original offer after a task preview");
        var press = new ConfirmationPress();
        press.Begin(turns.Current);
        var replacement = turns.Ask("blue", room, 1);
        Check(replacement.CanConfirm && press.Release(replacement) == null,
            "Pointer up cannot confirm a replacement even with the same target");
        press.Begin(replacement);
        turns.Ask("stop", room, 1);
        Check(press.Release(turns.Current) == null, "Stop between pointer down and up");
        var other = new ScopedTurns(new InteractionSession(1), TurnPolicy.Grounded);
        other.Begin(room, 1, "bring", Pair);
        var foreign = other.Ask("red", room, 1);
        active = Ask("red");
        press.Begin(active);
        Check(press.Release(foreign) == null && press.Release(active) == null,
            "Cross-session release consumes the press without confirming either turn");
        press.Begin(active);
        press.Cancel();
        Check(press.Release(active) == null, "Lost focus disarms confirmation");
        press.Begin(active);
        Check(press.Release(active) == active && press.Release(active) == null, "One release for the displayed ticket");
        Check(turns.Confirm(active, room, 1, _ => "") && turns.Settle(active, room, 1, _ => "",
            t => t.Target.Id == "ruby" && ++effects == 1) && active.Route == "succeeded", "Host can claim again after a stop");
        Check(!turns.Settle(active, room, 1, _ => "", _ => ++effects > 0) && effects == 1, "Settle once");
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
        Grounded();
        Console.WriteLine("Scoped turns: " + count + " managed checks passed.");
    }
}
