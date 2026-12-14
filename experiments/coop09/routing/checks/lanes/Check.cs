using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using LSM.GameAI;

static class Check
{
    static readonly HashSet<int> Active = new HashSet<int>();
    static readonly List<string> Observed = new List<string>();
    static int strings, hits, routes;

    static void Guard(string text)
    {
        ++strings;
        var matched = new List<int>();
        byte[] old = Legacy.Candidates(text), gate = Narrow.Candidates(text);
        for (int i = 0; i < Legacy.Patterns.Length; ++i)
        {
            bool expected = Legacy.Patterns[i].IsMatch(text), any = false;
            for (int j = 0; j < Narrow.Patterns[i].Length; ++j)
            {
                if (!Narrow.Patterns[i][j].IsMatch(text)) continue;
                if ((gate[i] & (1 << j)) == 0) throw new Exception($"Missing lane {i}/{j} on {text}");
                any = true;
                Active.Add(8 * i + j);
            }
            if (expected != any || Legacy.Hit(i, old, text) != expected || Narrow.Hit(i, gate, text) != expected ||
                Narrow.Hit(i, gate, text) != expected || gate[i] != (expected ? 128 : 0))
                throw new Exception($"Truth mismatch {i} on {text}");
            if (expected) { ++hits; matched.Add(i); }
        }
        Observed.Add("G " + string.Join(",", matched));
        if (Legacy.Ordinal(text, old) != Narrow.Ordinal(text, gate) || Legacy.Axis(text, old) != Narrow.Axis(text, gate))
            throw new Exception($"Extraction mismatch on {text}");
        int v = text.Count(c => c == '\ue000'), n = text.Count(c => c == '\ue001');
        foreach (bool offer in new[] { false, true })
            if (Legacy.Policy(text, old, v > 0, n > 0, v > 1, n > 1, offer) !=
                Narrow.Policy(text, gate, v > 0, n > 0, v > 1, n > 1, offer))
                throw new Exception($"Policy mismatch on {text}");
    }

    public static void Main(string[] args)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(args[0]));
        var verbs = new Dictionary<string, string[]> { ["lift"] = new[] { "lift", "拿", "举起" }, ["place"] = new[] { "place", "放好" } };
        var addresses = new[] { "ivy", "阿羽" };
        var old = new Legacy(verbs, addresses);
        var narrow = new Narrow(verbs, addresses);
        ObservedItem Item(string id, string label, params string[] names) =>
            new ObservedItem(id, 1, label, new[] { "lift", "place" }, Array.Empty<string>(), names);
        var contexts = new[] { new TurnContext("observer", 1, Array.Empty<ObservedItem>()),
            new TurnContext("observer", 2, new[] { Item("b", "red box", "box", "红盒"), Item("l", "blue lamp", "lamp", "蓝灯") }) };
        foreach (var entry in doc.RootElement.GetProperty("guard").EnumerateArray()) Guard(entry.GetString());
        foreach (var entry in doc.RootElement.GetProperty("public").EnumerateArray())
        {
            string text = entry.GetString();
            Guard(text);
            foreach (var context in contexts)
                foreach (string offer in new[] { "", "lift" })
                {
                    var a = old.Resolve(text, context, offer);
                    var b = narrow.Resolve(text, context, offer);
                    if (a != b || b.Reason == "timeout" || (text.Any(c => c >= '\ue000' && c <= '\ue002') &&
                        (b.Route != "none" || b.Reason != "invalid"))) throw new Exception($"Invalid public route {a}/{b} on {text}");
                    Observed.Add($"P {a.Route}/{a.Verb}/{a.TargetId}/{a.Reason}");
                    ++routes;
                }
        }
        int total = Narrow.Patterns.Sum(g => g.Length);
        if (Active.Count != total)
            throw new Exception("Unexercised lanes: " + string.Join(",", Narrow.Patterns.SelectMany((g, i) =>
                Enumerable.Range(0, g.Length).Where(j => !Active.Contains(i * 8 + j)).Select(j => $"{i}/{j}"))));
        File.WriteAllLines(args[1], Observed);
        Console.WriteLine($"LANES_CS_OK strings={strings} hit_guards={hits} lanes={Active.Count} public_routes={routes}");
    }
}
