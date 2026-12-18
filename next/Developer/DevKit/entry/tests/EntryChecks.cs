using System;
using System.Collections.Generic;
using System.IO;
using GameCueSamples;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

static class EntryChecks
{
    static int checks;
    static void Need(bool ok, string name)
    {
        if (!ok) throw new InvalidOperationException(name);
        checks++;
    }

    const string Rack = "Label the spool rack.";
    const string Spool = "给线轴贴签。";

    static void DeskChecks(SpeechHead head)
    {
        var desk = new LabelDesk();
        var port = desk.Connect(head);
        var other = desk.Connect(head, "partner");
        Need(port.Ask(Rack, 1).Route == "clarify" && port.Pending == null, "absent rack");
        desk.ToggleRack();
        var shown = port.Ask(Rack, 2);
        Need(shown.Route == "preview" && shown.Verb == "label" && shown.TargetId == "rack", "rack visible");
        Need(!port.Settle(shown, 2) && !port.Running && !desk.Tagged("rack"), "premature effect");
        Need(port.Confirm(shown, 3) && port.Running && !desk.Tagged("rack"), "reserve only");
        Need(!port.Confirm(shown, 3), "duplicate confirm");
        var competing = other.Ask(Rack, 3);
        Need(competing.Route == "preview" && !other.Confirm(competing, 4), "race");
        port.Stop();
        Need(!port.Settle(shown, 4) && !desk.Tagged("rack"), "withdraw reservation");
        var released = other.Ask(Rack, 5);
        Need(other.Confirm(released, 6), "claim released");
        Need(other.Settle(released, 7) && desk.Tagged("rack"), "verified effect");
        Need(!other.Settle(released, 7) && other.Pending == null, "no repeat");
        Need(!desk.Tagged("spool") && !desk.Tagged("lantern"), "no substitution");
        desk.ReplaceItems();
        foreach (string text in new[] { "Stop!", "明天早餐吃啥？", "", "取消。" })
        {
            var old = port.Ask(Spool, 8);
            Need(port.Confirm(old, 8), "begin before withdrawal");
            var reply = port.Ask(text, 8);
            Need(reply.Route == (text == "Stop!" || text == "取消。" ? "cancel" : "none") ||
                (text == "" && reply.Route != "preview"), "route after withdrawal");
            Need(!port.Settle(old, 8) && !desk.Tagged("spool") && port.Pending == null, "no prior effect");
        }
        var held = port.Ask(Spool, 8);
        Need(port.Confirm(held, 8), "reserve before long paste");
        Need(port.Ask("Label the spool.".PadRight(256) + "Stop!", 9).Reason == "too_long", "no clipped input");
        Need(!port.Settle(held, 9) && !desk.Tagged("spool"), "long paste revokes");
        Need(port.Ask(new string('x', 255) + "\U0001F332", 9).Reason == "too_long", "UTF-16 length");
        var first = port.Ask(Spool, 10);
        var next = port.Ask(Spool, 10);
        Need(!port.Confirm(first, 11) && port.Confirm(next, 11), "stale press");
        Need(!port.Settle(first, 11) && port.Running, "stale completion");
        desk.TogglePermission();
        desk.TogglePermission();
        Need(!port.Settle(next, 12) && !desk.Tagged("spool"), "withdraw and restore");
        first = port.Ask(Spool, 13);
        desk.ReplaceItems();
        Need(!port.Confirm(first, 14), "replacement");
        first = port.Ask(Spool, 15);
        Need(!port.Confirm(first, 15 + LabelDesk.TtlMs), "expiry");
        first = port.Ask(Spool, 31000);
        Need(port.Confirm(first, 31001) && !port.Settle(first, 31000), "rollback");
        first = port.Ask(Spool, 32000);
        Need(port.Confirm(first, 32000) && !port.Settle(first, 62000), "execution expiry");
    }

    static void Names(SpeechHead head)
    {
        var terms = new[] { "Willow", "Willow Pier", "Willow Garden", "柳湾", "柳湾花园", "柳湾码头" };
        var nicknames = new[] { "WiLLOW", "柳湾" };
        var book = new SpeechGlossary(terms, nicknames);
        nicknames[0] = "garden";
        var item = new ObservedItem("garden", 1, "Willow Garden", new[] { "label" },
            Array.Empty<string>(), new[] { "柳湾花园", "柳湾", "Willow" }, 1);
        var frame = new TurnContext("keeper", 1, new[] { item });
        var reader = new SpeechReader(head, new InteractionSession(1),
            new Dictionary<string,string[]> { { "label", new[] { "label", "贴签" } } });
        reader.SetGlossary(book);
        int tick = 0;
        foreach (string raw in new[] { "Label Willow.", "给柳湾贴签。", "Label Willow Pier.", "给柳湾码头贴签。" })
        {
            Need(book.Missing(raw,frame), "nickname not sufficient");
            var held = reader.Ask(raw,frame,++tick);
            Need(!held.CanConfirm && held.Route != "preview", "nickname cannot grant a claim");
        }
        foreach (string raw in new[] { "Label Willow Garden.", "给柳湾花园贴签。" })
        {
            Need(!book.Missing(raw,frame), "full public name");
            var visible = reader.Ask(raw,frame,++tick);
            Need(visible.CanConfirm && visible.TargetId == "garden", "longer name wins");
        }
        foreach (string invalid in new[] { "wil", "", "outside", "Willow\u2028" })
        {
            bool refused = false;
            try { new SpeechGlossary(terms, new[] { invalid }); }
            catch (ArgumentException) { refused = true; }
            Need(refused, "unknown or invalid policy term");
        }
        reader.SetGlossary(null);
        foreach (string raw in new[] { "Label Willow Pier.", "给柳湾码头贴签。" })
            Need(!reader.Ask(raw,frame,++tick).CanConfirm, "fragment without glossary");
    }

    static void BoundaryChecks(SpeechHead head)
    {
        foreach (bool atSettle in new[] { false, true })
        foreach (string mode in new[] { "generation", "distance", "actor", "hidden", "reload", "missing",
            "stop_observe", "stop_gate", "deny", "nested", "throw_gate", "throw_observe" })
        {
            var ledger = new InteractionSession(1);
            var reader = new SpeechReader(head, ledger, new Dictionary<string, string[]> { { "label", new[] { "label" } } });
            CommandPort port = null;
            int effects = 0;
            string change = "";
            TurnContext Observe()
            {
                if (change == "throw_observe") throw new ApplicationException();
                if (change == "stop_observe") port.Stop();
                if (change == "missing") return null;
                var item = new ObservedItem("v", change == "generation" ? 2 : 1, "vase",
                    new[] { "label" }, Array.Empty<string>(), null, change == "distance" ? 2 : 1);
                return new TurnContext(change == "actor" ? "other" : "helper", 1,
                    change == "hidden" ? Array.Empty<ObservedItem>() : new[] { item });
            }
            string Check(Interaction action)
            {
                if (change == "stop_gate") port.Stop();
                if (change == "nested") Need(port.Ask("Stop!", 2).Route == "stale", "nested ask");
                if (change == "throw_gate") throw new ApplicationException();
                return change == "deny" ? "denied" : "";
            }
            port = new CommandPort(reader, Observe, Check, action => { effects++; return true; });
            var view = port.Ask("Label the vase.", 1);
            Need(view.Route == "preview" && (!atSettle || port.Confirm(view, 1)), "fixture");
            change = mode;
            if (mode == "reload") ledger.Reset(2);
            bool success = false, threw = false;
            try { success = atSettle ? port.Settle(view, 2) : port.Confirm(view, 2); }
            catch (ApplicationException) { threw = true; }
            Need(!success && threw == mode.StartsWith("throw_", StringComparison.Ordinal), "reject " + mode);
            Need(!port.Settle(view, 2) && effects == 0 && port.Pending == null, "retire " + mode);
            change = "";
            var again = port.Ask("Label the vase.", 3);
            Need(port.Confirm(again, 4) && port.Settle(again, 5) && effects == 1, "recovery " + mode);
        }
    }

    static void EffectChecks(SpeechHead head)
    {
        foreach (string mode in new[] { "unverified", "stop", "exception", "ok" })
        {
            var reader = new SpeechReader(head, new InteractionSession(1),
                new Dictionary<string, string[]> { { "label", new[] { "label" } } });
            int writes = 0;
            var vase = new ObservedItem("v", 1, "vase", new[] { "label" }, Array.Empty<string>());
            CommandPort port = null;
            bool Apply(Interaction action)
            {
                writes++;
                if (mode == "stop") port.Stop();
                if (mode == "exception") throw new ApplicationException();
                return mode != "unverified";
            }
            port = new CommandPort(reader, () => new TurnContext("helper", 1, new[] { vase }), _ => "", Apply);
            var view = port.Ask("Label the vase.", 1);
            Need(port.Confirm(view, 2), "effect setup");
            bool done = false, threw = false;
            try { done = port.Settle(view, 3); }
            catch (ApplicationException) { threw = true; }
            Need(done == (mode == "ok") && threw == (mode == "exception"), "effect status");
            Need(!port.Settle(view, 4) && writes == 1 && port.Pending == null, "never retry");
        }
    }

    public static void Main()
    {
        var head = new SpeechHead(File.ReadAllBytes("speech.bin"));
        Names(head);
        DeskChecks(head);
        BoundaryChecks(head);
        EffectChecks(head);
        Console.WriteLine("GAMECUE_ENTRY checks=" + checks);
    }
}
