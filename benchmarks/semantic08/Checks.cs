// Synthetic assertions are independent of the public development panel.
internal static class Checks
{
    internal static void Run()
    {
        int count = 0;
        void Check(bool condition)
        {
            if (!condition) throw new InvalidOperationException($"Check {count + 1}");
            count++;
        }

        var en = new Scene("bring", "key", ["red brass key", "red ceramic key", "blue brass key"]);
        var zh = new Scene("inspect", "镜子", ["樱花图案镜子", "萤火虫镜子"]);
        Check(Cue.Parse("Could you bring me the ceramic key?", en, "en") == ("ceramic", null));
        Check(Cue.Parse("请检查萤火虫镜子。", zh, "zh") == ("萤火虫", null));
        Check(Cue.Describe("带把手的镜子", zh.Noun, "zh") == "带把手");
        Check(Cue.Describe("KEYSTONE key", en.Noun, "en") == "keystone");
        Check(Cue.Covers("red brass", ["brass", "red"], "en"));
        Check(!Cue.Covers("red brass", ["brass", "brass"], "en"));
        Check(!Cue.Covers("白色方形", ["白", "形"], "zh"));
        string[] labels = ["red brass", "red ceramic", "blue brass"];
        Check(Cue.Fragments(labels[1], labels, "en").SequenceEqual(["red", "ceramic"]));
        Check(Cue.Fragments(labels[1], labels.Reverse().ToArray(), "en").SequenceEqual(["red", "ceramic"]));
        Check(Cue.Fragments("咖啡🌙", ["咖啡🌙", "星星🌙"], "zh").Single() == "咖啡");

        int calls = 0;
        float[] Synthetic(string s)
        {
            calls++;
            return s.Contains("ceramic", StringComparison.Ordinal) ? [1f, 0f] : [0f, 1f];
        }
        var index = new LabelIndex(en, "en", false, Synthetic);
        Check(calls == index.VectorCount);
        calls = 0;
        foreach (string text in new[] { "Bring me the key", "I need to bring the red key",
            "Bring the key above the other one", "Bring the key without the mark", "Bring the key or the ring",
            "Bring the key, sorry I meant another one", "Bring the other key then bring the key back" })
            Check(Decision.Pick(index.Measure(text, Synthetic)).Slot == null);
        Check(calls == 0);
        var literal = Decision.Pick(index.Measure("Bring the ceramic key", Synthetic));
        Check(literal == new Vote(1, "literal") && calls == 1);
        Check(Decision.Pick(index.Measure("Bring the red key", Synthetic)) == new Vote(null, "shared"));
        Check(Decision.Pick(index.Measure("Bring the ceramic key", Synthetic)) == literal && calls == 3);
        var reverse = new LabelIndex(en with { Labels = [en.Labels[1], en.Labels[2], en.Labels[0]] }, "en", false, Synthetic);
        Check(Decision.Pick(reverse.Measure("Bring the ceramic key", Synthetic)) == new Vote(0, "literal"));
        var Chinese = new LabelIndex(zh, "zh", false, Synthetic);
        foreach (string text in new[] { "别检查樱花镜子", "检查樱花旁边的镜子", "检查镜子，不对，换成右边的" })
            Check(Decision.Pick(Chinese.Measure(text, Synthetic)).Slot == null);
        var incomplete = new LabelIndex(en with { Labels = ["key", "ceramic key"] }, "en", false, Synthetic);
        Check(Decision.Pick(incomplete.Measure("Bring the ceramic key", Synthetic)) == new Vote(null, "incomplete"));

        var raw = new Evidence([6700, 7200], [], [], []);
        Check(Decision.Pick(raw) == new Vote(1, "raw"));
        Check(Decision.Pick(raw with { Full = [6701, 7200] }).Slot == null);
        Check(Decision.Pick(raw with { Full = [6000, 7199] }).Slot == null);
        var e = new Evidence([5000, 4500], [5000, 4500], [6000, 5500], [false, false]);
        Check(Decision.Pick(e) == new Vote(0, "semantic"));
        Check(Decision.Pick(e with { Full = [5000, 4501] }).Slot == null);
        Check(Decision.Pick(e with { Clean = [4999, 4000] }).Slot == null);
        Check(Decision.Pick(e with { Peak = [5999, 5000] }).Slot == null);
        Check(Decision.Pick(e with { Peak = [9000, 9000] }).Slot == null);
        Check(Decision.Pick(e with { Peak = [6000, 7200] }).Slot == null);
        Check(Decision.Pick(e with { Covered = [false, true] }).Slot == null);
        Check(Decision.Pick(e with { Covered = [true, false], Clean = [5000, 4800] }).Slot == 0);
        Check(Decision.Pick(e with { Covered = [true, false], Clean = [5000, 4801] }).Slot == null);
        Console.WriteLine($"Passed {count} retrieval checks");
    }
}
