using System;
using LSM.GameAI;

internal static class LegacyCheck
{
    static int tests, failures;

    static ObservedItem Item(string id, string label, string verb, params string[] aliases) =>
        new ObservedItem(id, 1, label, new[] { verb }, Array.Empty<string>(), aliases);

    static void Check(bool valid, TurnPolicy policy, string input, string detail)
    {
        ++tests;
        if (valid) return;
        ++failures;
        Console.Error.WriteLine($"{policy} [{input}] {detail}");
    }

    static void Interrupt(TurnPolicy policy, string input, string expected)
    {
        var items = new[] { Item("a", "alpha", "bring", "甲"), Item("b", "beta", "bring", "乙") };
        var context = new TurnContext("one", 1, items);
        var session = new InteractionSession(1);
        var turns = new ScopedTurns(session, policy);
        var old = turns.Ask("bring alpha", context, 1);
        if (old.TargetId != "a" || !turns.Confirm(old, context, 1, _ => ""))
            throw new InvalidOperationException("Could not establish the running action.");
        var next = turns.Ask(input, context, 1);
        string route = next.Route + "/" + next.Reason;
        int checks = 0, effects = 0;
        bool settled = turns.Settle(old, context, 2, _ => { checks++; return ""; }, _ => ++effects == 1);
        bool kept = expected == "running";
        bool ok = kept ? next == old && settled && checks == 1 && effects == 1 :
            next != old && next.Route == expected && !next.CanConfirm && next.Token == "" &&
            !settled && checks == 0 && effects == 0;
        Check(ok, policy, input, $"expected {expected}, got {route}, effects={effects}");
        // A different actor must be able to claim the old target on the same ledger.
        var other = new TurnContext("two", 1, items);
        var second = new ScopedTurns(session, policy);
        var fresh = second.Ask("bring alpha", other, 2);
        Check(second.Confirm(fresh, other, 2, _ => ""), policy, input, "leaked target claim");
    }

    static void Target(TurnPolicy policy, ObservedItem item, string input, bool allowed, params ObservedItem[] others)
    {
        var options = new ObservedItem[1+others.Length];
        options[0] = item;
        others.CopyTo(options, 1);
        var context = new TurnContext("one", 1, options);
        var turns = new ScopedTurns(new InteractionSession(1), policy);
        var next = turns.Ask(input, context, 1);
        bool ok = allowed ? next.CanConfirm && next.TargetId == item.Id :
            !next.CanConfirm && next.TargetId == "" && !turns.Confirm(next, context, 1, _ => "");
        Check(ok, policy, input, $"expected preview={allowed}, got {next.Route}/{next.Reason} {next.TargetId}");
    }

    static int Main()
    {
        Console.OutputEncoding = new System.Text.UTF8Encoding(false);
        foreach (var policy in new[] { TurnPolicy.Standard, TurnPolicy.Scoped })
        {
            foreach (var input in new[] { "改成乙", "switch to beta", "改为乙", "change it to beta",
                new string('x', 260) + " cancel", "换成乙", "把目标换成乙", "不要取消，改成乙", "Don't stop, switch to beta", "她说“改成甲”，但我现在要改成乙" })
                Interrupt(policy, input, "clarify");
            foreach (var input in new[] { "取消", "stop", "他说等一下，但我现在要取消",
                "撤销", "先停手", "先别继续", "undo the last command", "abort", "他说“改成乙”，现在取消", "He said wait, but now I want to cancel.",
                "她说‘不要取消’，但我现在要取消。" })
                Interrupt(policy, input, "cancel");
            foreach (var input in new[] { "他说改成乙", "He said stop", "他说“等一下，但我现在要取消”",
                "She said \"wait, but now I want to cancel.\"", "不要取消", "Don't stop", "Should I switch to beta?",
                "What if I cancel?", "要不要改成乙？", "what's for breakfast?", "你好",
                "他说“等一下，但我现在要取消", "『改成乙』", "'switch to beta'", "‘改成乙’",
                "I don't want to cancel", "不要撤销", "do not abort", "别停手", "I don't want to stop", "他说取消，但我现在不想取消", "I might switch to beta." })
                Interrupt(policy, input, "running");

            var hatch = Item("h1", "south hatch", "open", "南舱门");
            Target(policy, hatch, "open north hatch", false);
            Target(policy, hatch, "打开北舱门", false);
            Target(policy, hatch, "open south hatch", true);
            Target(policy, hatch, "打开南舱门", true);
            Target(policy, hatch, "open", true);
            var shortName = Item("h2", "south hatch", "open", "hatch", "舱门");
            Target(policy, shortName, "open north hatch", false);
            Target(policy, shortName, "please open the north hatch", false);
            Target(policy, shortName, "帮我打开北舱门", false);
            Target(policy, shortName, "open the south hatch, please!", true);
            Target(policy, shortName, "open hatch", true);
            var door = Item("d1", "red portal", "open");
            Target(policy, shortName, "open north hatch", false, door);
            Target(policy, shortName, "打开北舱门", false, door);
            Target(policy, shortName, "open south hatch", true, door);
            Target(policy, shortName, "open hatch", true, door);
            Target(policy, shortName, "open.", true);
            Target(policy, shortName, "open please", true);
            Target(policy, shortName, "please open the red window", false);
            var parcel = Item("g1", "blue parcel", "bring", "parcel");
            Target(policy, parcel, "bring red parcel", false);
            Target(policy, parcel, "bring blue parcel to me", true);
            var path = Item("d2", "west avenue", "visit", "avenue");
            Target(policy, path, "go to east avenue", false);
            Target(policy, path, "go to west avenue", true);
            var signal = Item("s1", "beacon", "calibrate");
            Target(policy, signal, "calibrate", true);
            Target(policy, signal, "calibrate solar dial", false);
            Target(policy, Item("a", "alpha", "bring"), "bring", false);
        }
        Console.WriteLine($"Legacy receipts: {tests - failures}/{tests} checks passed.");
        return failures == 0 ? 0 : 1;
    }
}
