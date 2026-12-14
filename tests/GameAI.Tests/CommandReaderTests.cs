using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using LSM.GameAI;

internal static class CommandReaderTests
{
    static readonly Dictionary<string, string[]> Verbs = new Dictionary<string, string[]>()
    {
        { "scan", new[] { "scan", "check", "checking", "检查", "扫描", "看看" } },
        { "paint", new[] { "paint", "涂色" } }
    };

    static ObservedItem Box(string id, string label, string[] names, float distance, params string[] verbs) =>
        new ObservedItem(id, 1, label, verbs, Array.Empty<string>(), names, distance, distance - 1);

    static void CheckOrder(CommandLanguage language)
    {
        const int size = 128;
        var positions = Enumerable.Range(0, size).ToDictionary(i => "k" + i, i => (i - 64) / 64f);
        var items = Enumerable.Range(0, size).Select(i => new ObservedItem(
            "k" + i, 1, "Plate " + i, i == 1 ? new[] { "scan" } : new[] { "scan", "paint" },
            Array.Empty<string>(), new[] { "plate", "盘子" }, i + 1, 0)).ToArray();
        var strict = new CommandLanguage(Verbs, true);
        for (int pass = 0; pass < 2; pass++)
        {
            var frame = new TurnContext("host", 1, items, null, positions);
            for (int k = 1; k <= size; k++)
            {
                string suffix = k % 100 >= 11 && k % 100 <= 13 ? "th" :
                    k % 10 == 1 ? "st" : k % 10 == 2 ? "nd" : k % 10 == 3 ? "rd" : "th";
                var left = language.Resolve("scan the " + k + suffix + " from the left", frame);
                var right = language.Resolve("从右往左数第" + k + "个", frame, "scan");
                if (left.Route != "preview" || left.TargetId != "k" + (k - 1) ||
                    right.Route != "preview" || right.TargetId != "k" + (size - k))
                    throw new Exception($"Ordinal mismatch for {k}, left {left}, right {right}");
            }
            if (strict.Resolve("paint the second from the left", frame).Route != "clarify" ||
                language.Resolve("paint the second from the left", frame).TargetId != "k2")
                throw new Exception("Ordinal bypassed capability policy.");
            foreach (var text in new[] { "scan the 129th from the right", "scan the 0th from the left",
                "scan the 13rd from the left", "scan the second or third from the right",
                "从右往左数第129个", "从左往右数第零个", "从左侧数第二个，算了" })
                if (language.Resolve(text, frame, "scan").Route == "preview")
                    throw new Exception("Unsupported ordinal became actionable.");
            Array.Reverse(items);
        }
        positions["k1"] = positions["k0"];
        var tied = new TurnContext("host", 1, items, null, positions);
        foreach (string text in new[] { "scan the second from the left", "从右起第127个", "从左往右第二个" })
            if (language.Resolve(text, tied, "scan").Route != "clarify")
                throw new Exception("Ordered tie must ask again.");
    }

    // A short alias shared with a vanished or untrusted row is not a substitute.
    static void CheckAbsent(string label, string[] names, string[] present, string[] absent)
    {
        var lamp = Box("only", label, names, 1, "scan");
        var room = new TurnContext("host", 1, new[] { lamp }, null, new Dictionary<string, float> { ["only"] = -1 });
        foreach (var strict in new[] { false, true })
        {
            var reader = new LiveCommands(new InteractionSession(1), Verbs, strict);
            foreach (string input in present)
                if (!reader.Ask(input, room, 1).CanConfirm) throw new Exception("Lost a present referent " + input);
            foreach (string input in absent)
            {
                var choice = reader.Ask(input, room, 2);
                if (choice.CanConfirm || choice.Route == "preview")
                    throw new Exception("Substituted after disappearance " + input);
            }
        }
    }

    public static void Run()
    {
        var language = new CommandLanguage(Verbs, new[] { "Nori", "诺里" });
        CheckOrder(language);
        CheckAbsent("Green lamp at desk", new[] { "lamp", "clover" },
            new[] { "scan green lamp", "scan the green lamp at desk", "scan clover", "scan the lamp" },
            new[] { "scan the blue lamp", "scan the lamp at gate", "scan the green lamp behind desk", "scan the left blue lamp", "scan the lamp or poppy", "scan poppy or clover", "scan the lamp in darkness", "scan the lamp, no, poppy" });
        CheckAbsent("仓库绿色台灯", new[] { "台灯", "三叶草" },
            new[] { "扫描绿色台灯", "检查仓库的绿色台灯", "检查台灯", "检查三叶草" },
            new[] { "检查银色台灯", "检查仓库的黄色台灯", "检查码头绿色台灯", "检查左边的蓝色台灯", "扫描三叶草或向日葵", "扫描向日葵或者三叶草", "扫描三叶草，不对，换成向日葵" });
        var items = new[]
        {
            Box("a", "Mint box", new[] { "mint", "薄荷箱", "box", "箱子" }, 1, "scan"),
            Box("b", "Amber box", new[] { "amber", "琥珀箱", "box", "箱子" }, 2, "scan", "paint")
        };
        var player = new Dictionary<string, float> { ["a"] = 2, ["b"] = 1 };
        var axis = new Dictionary<string, float> { ["a"] = -1, ["b"] = 1 };
        int count = 0;
        foreach (var order in new[] { items, items.Reverse().ToArray() })
        {
            var room = new TurnContext("host", 1, order, player, axis);
            var strict = new LiveCommands(new InteractionSession(1), Verbs, strictReference: true,
                addresses: new[] { "Nori", "诺里" });
            foreach (string input in new[] { "Paint the left box", "给左边的箱子涂色", "Paint the nearest box" })
            {
                var exact = strict.Ask(input, room, 0);
                if (exact.Route != "clarify" || exact.CanConfirm || exact.Token != "")
                    throw new Exception("Substituted a different object in strict mode.");
            }
            if (!strict.Ask("Paint the right box", room, 1).CanConfirm ||
                language.Resolve("Paint the nearest box", room).TargetId != "b")
                throw new Exception("The visible and eligible reference policies disagree with their contracts.");
            foreach (string line in File.ReadLines("godot/tests/command_strict_cases.txt"))
            {
                if (line.StartsWith("#") || line.Length == 0) continue;
                var cells = line.Split('|');
                var choice = strict.Ask(cells[2], room, count + 2, cells[0] == "-" ? "" : cells[0]);
                string actual = choice.Route == "preview" ? choice.Verb + "/" + choice.TargetId : choice.Route;
                if (cells[1] != actual || choice.CanConfirm != (choice.Route == "preview"))
                    throw new Exception($"Strict command {count + 1}: {actual}, expected {cells[1]}");
                count++;
            }
            foreach (string line in File.ReadLines("godot/tests/command_cases.txt")
                .Concat(File.ReadLines("godot/tests/command_discourse_cases.txt")))
            {
                if (line.StartsWith("#") || line.Length == 0) continue;
                var cells = line.Split('|');
                var choice = language.Resolve(cells[2], room, cells[0] == "-" ? "" : cells[0]);
                string actual = choice.Route == "preview" ? choice.Verb + "/" + choice.TargetId : choice.Route;
                if (cells[1] != actual || string.IsNullOrEmpty(choice.Reason) ||
                    (choice.Route != "preview" && (choice.Verb != "" || choice.TargetId != "")))
                    throw new Exception($"Command {count + 1}: {actual} ({choice.Reason}), expected {cells[1]}");
                count++;
            }
        }
        if (count < 1622) throw new Exception("Missing bilingual checks.");

        var incomplete = new TurnContext("host", 1, items, new Dictionary<string, float> { ["a"] = 2 });
        foreach (string text in new[] { "scan the rightmost", "scan the box nearest me", "scan box" })
            if (language.Resolve(text, incomplete).Route != "clarify")
                throw new Exception("Missing coordinates or a shared alias must not select an object.");
        var tie = new TurnContext("host", 1, items, new Dictionary<string, float> { ["a"] = 2, ["b"] = 2.0001f });
        if (language.Resolve("scan the box nearest me", tie).Route != "clarify")
            throw new Exception("An unstable distance won a tie.");
        var deceptive = new TurnContext("host", 1, new[]
        {
            Box("secret", "item", new[] { "stop", ".*", "scan", "(a+)+$" }, 1, "scan")
        });
        foreach (string s in new[] { "scan secret", "scan anything", "scan item", "\ue000 item", "scan(a)", "STOP" })
            if (language.Resolve(s, deceptive, "scan").Route == "preview")
                throw new Exception("Slot injection, literal collision, ID or hidden cancel.");
        if (language.Resolve("stop", deceptive, "scan").Route != "cancel")
            throw new Exception("An alias hid stop.");
    }
}
