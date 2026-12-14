using System;
using System.Collections.Generic;
using LSM.GameAI;

internal static class LiveCommandSafety
{
    static Dictionary<string, string[]> Schema() => new Dictionary<string, string[]>
    {
        { "scan", new[] { "scan", "扫描" } },
        { "paint", new[] { "paint", "涂色" } }
    };

    static TurnContext Room(string actor = "bot", long revision = 1, long generation = 2,
        bool grant = true, float distance = 2, float player = 4, float x = -2, bool reverse = false)
    {
        var items = new[]
        {
            new ObservedItem("item.1", generation, "Mint box", new[] { grant ? "scan" : "paint" },
                Array.Empty<string>(), new[] { "mint", "薄荷箱" }, distance),
            new ObservedItem("item.2", 1, "Amber box", new[] { "paint" },
                Array.Empty<string>(), new[] { "amber", "琥珀箱" }, 5)
        };
        if (reverse) Array.Reverse(items);
        return new TurnContext(actor, revision, items,
            new Dictionary<string, float> { { "item.1", player } },
            new Dictionary<string, float> { { "item.1", x } });
    }

    static void Check(bool ok, string reason)
    {
        if (!ok) throw new Exception("Live command: " + reason);
    }

    static string Allow(Interaction _) => "";
    static bool Unexpected(Interaction _) => throw new Exception("An unauthorized effect ran.");

    public static void Run()
    {
        CheckDelivery();
        CheckLifetime();
        CheckCallbacks();
        CheckWorld();
    }

    static void CheckDelivery()
    {
        var schema = Schema();
        var commands = new LiveCommands(new InteractionSession(1), schema);
        schema["scan"][0] = "";
        schema.Clear();
        var room = Room();
        var first = commands.Ask("scan mint", room, 0);
        Check(first.CanConfirm && first.Route == "preview" && first.Verb == "scan" &&
            first.TargetId == "item.1" && first.Token.Length > 0, "custom schema or ID");
        Check(!commands.Settle(first, room, 0, Allow, Unexpected), "settled without consent");
        var press = new ConfirmationPress();
        press.Begin(first);
        var ticket = commands.Ask("paint amber", room, 1);
        Check(ticket.CanConfirm && ticket.Verb == "paint" && ticket.TargetId == "item.2" &&
            ticket.Token != first.Token && !first.CanConfirm, "replacement");
        Check(press.Release(ticket) == null && !commands.Confirm(first, room, 1, Allow), "stale press");
        int calls = 0;
        string Verify(Interaction action)
        {
            Check(action.Token == ticket.Token && action.Actor == "bot" && action.Verb == "paint" &&
                action.Target.Id == "item.2" && action.Target.Generation == 1, "wrong event");
            calls++;
            return "";
        }
        Check(commands.Confirm(ticket, Room(reverse: true), 2, Verify) &&
            !commands.Confirm(ticket, room, 2, Verify), "confirmation was not single-use");
        Check(ticket.Route == "running" && !ticket.CanConfirm && calls == 1, "guard count");
        int effects = 0;
        Check(commands.Settle(ticket, room, 3, Verify, _ => ++effects == 1), "verified effect");
        Check(!commands.Settle(ticket, room, 3, Verify, Unexpected) && calls == 2 && effects == 1 &&
            commands.Current.Route == "succeeded", "duplicate effect");

        var running = commands.Ask("扫描薄荷箱", room, 4);
        Check(commands.Confirm(running, room, 4, Allow), "localized command");
        var stop = commands.Ask("stop", room, 5);
        Check(stop.Route == "cancel" && !stop.CanConfirm && stop.Token == "" &&
            !commands.Settle(running, room, 5, Allow, Unexpected), "cancel running command");
        Check(!commands.Ask("scan mint", Room(grant: false), 6).CanConfirm, "missing item grant");
        Check(!commands.Ask("scan mint", room, 7, "unknown").CanConfirm, "unknown offer");
    }

    static void CheckLifetime()
    {
        var commands = new LiveCommands(new InteractionSession(1), Schema(), ttl: 3);
        var room = Room();
        foreach (var changed in new[] { Room("other"), Room(revision: 2), Room(generation: 3),
            Room(grant: false), Room(distance: 3), Room(player: 5), Room(x: 0) })
        {
            var preview = commands.Ask("scan mint", room, 0);
            Check(preview.CanConfirm && !commands.Confirm(preview, changed, 0, Allow) &&
                !commands.Confirm(preview, room, 0, Allow), "stale context or revived preview");
            var action = commands.Ask("scan mint", room, 0);
            Check(commands.Confirm(action, room, 0, Allow) &&
                !commands.Settle(action, changed, 0, Allow, Unexpected) &&
                !commands.Settle(action, room, 0, Allow, Unexpected), "changed before effect");
        }
        var ticket = commands.Ask("scan mint", room, 0);
        Check(!commands.Confirm(ticket, room, 3, Allow) && !ticket.CanConfirm, "expired preview");
        ticket = commands.Ask("scan mint", room, 3);
        Check(commands.Confirm(ticket, room, 5, Allow) &&
            !commands.Settle(ticket, room, 6, Allow, Unexpected), "expired running action");
        ticket = commands.Ask("scan mint", room, 7);
        Check(!commands.Confirm(ticket, room, 6, Allow) && !commands.Confirm(ticket, room, 7, Allow),
            "rollback retained authority");
        ticket = commands.Ask("scan mint", room, 8);
        Check(!commands.Ask("", room, 8).CanConfirm && !commands.Confirm(ticket, room, 8, Allow),
            "empty replacement retained a preview");
        Check(!commands.Ask("scan mint", room, long.MaxValue).CanConfirm, "overflowing expiry");
    }

    static void CheckCallbacks()
    {
        var room = Room();
        var commands = new LiveCommands(new InteractionSession(1), Schema());
        ScopedTurn Ask() => commands.Ask("scan mint", room, 0);
        var ticket = Ask();
        Check(!commands.Confirm(ticket, room, 0, _ => "locked") && ticket.Route == "blocked" &&
            !commands.Confirm(ticket, room, 0, Allow), "refusal was reversible");
        ticket = Ask();
        Check(commands.Confirm(ticket, room, 0, Allow) &&
            !commands.Settle(ticket, room, 0, _ => "locked", Unexpected), "second guard");
        ticket = Ask();
        Check(!commands.Confirm(ticket, room, 0, _ => { commands.Invalidate(); return ""; }),
            "invalidation inside guard");
        ticket = Ask();
        Check(commands.Confirm(ticket, room, 0, Allow) &&
            !commands.Settle(ticket, room, 0, _ => { commands.Ask("stop", room, 0); return ""; }, Unexpected),
            "nested cancellation");
        ticket = Ask();
        Check(commands.Confirm(ticket, room, 0, Allow) &&
            commands.Settle(ticket, room, 0, Allow, _ => !commands.Settle(ticket, room, 0, Allow, Unexpected)),
            "recursive effect");
        ticket = Ask();
        Check(commands.Confirm(ticket, room, 0, Allow), "new receipt after callback");
        bool threw = false;
        try { commands.Settle(ticket, room, 0, Allow, _ => throw new InvalidOperationException()); }
        catch (InvalidOperationException) { threw = true; }
        Check(threw && ticket.Route == "failed" && !commands.Settle(ticket, room, 0, Allow, Unexpected),
            "throwing effect retained authority");
    }

    static void CheckWorld()
    {
        var world = new InteractionSession(1);
        var a = new LiveCommands(world, Schema());
        var b = new LiveCommands(world, Schema());
        var one = Room();
        var two = Room("second");
        var first = a.Ask("scan mint", one, 3);
        Check(!b.Ask("scan mint", one, 3).CanConfirm && a.Confirm(first, one, 3, Allow),
            "second stream stole a live actor");
        var other = b.Ask("scan mint", two, 3);
        Check(!b.Confirm(other, two, 3, Allow) && other.Reason == "busy", "double claim");
        a.Invalidate();
        Check(!a.Settle(first, one, 3, Allow, Unexpected), "invalidated transfer");
        other = b.Ask("scan mint", two, 3);
        Check(b.Confirm(other, two, 3, Allow), "claim not released");
        world.Reset(2);
        Check(!b.Settle(other, two, 0, Allow, Unexpected) &&
            b.Ask("scan mint", two, 0).CanConfirm, "load carried over authority");
    }
}
