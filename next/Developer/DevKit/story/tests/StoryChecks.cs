using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using LSM.GameAI;

// Replay the same host calls under .NET and Unity's Mono runtime.
static class StoryChecks
{
    static readonly Dictionary<string, StoryAdvisor> Actors = new Dictionary<string, StoryAdvisor>();
    static readonly Dictionary<string, StoryAdvisor.Ticket> Tickets = new Dictionary<string, StoryAdvisor.Ticket>();
    static long Time(string s) => long.Parse(s, CultureInfo.InvariantCulture);
    static string[] Ids(string s) => s == "" ? Array.Empty<string>() : s.Split(',');
    static string Payload(string s) => Encoding.UTF8.GetString(Convert.FromBase64String(s)).Substring(1);
    static string Flag(bool b) => b ? "1" : "0";

    static string Run(string[] p)
    {
        if (p[0] == "new")
        {
            var ids = Ids(p[5]);
            var traits = Ids(p[7]);
            try
            {
                Actors[p[1]] = new StoryAdvisor(p[2], p[3], p[4], ids, p[6] == "1", traits);
                ids[0] = "changed";
                if (traits.Length > 0) traits[0] = "changed";
                return "1";
            }
            catch (ArgumentException) { return "0"; }
        }
        StoryAdvisor a = Actors[p[1]];
        switch (p[0])
        {
            case "instructions": return StoryAdvisor.Instructions;
            case "update": return Flag(a.Update(Time(p[2]), p[3], p[4], p[5], p[6],
                p[7] == "1", p[8] == "1", p[9] == "1"));
            case "observe": return Flag(a.Observe(Time(p[2]), p[3]));
            case "request":
                var t = a.Request(Time(p[3]), int.Parse(p[4], CultureInfo.InvariantCulture));
                Tickets[p[2]] = t;
                return Flag(t != null);
            case "prompt": return Tickets[p[2]].Prompt;
            case "generation": return Tickets[p[2]].Generation.ToString(CultureInfo.InvariantCulture);
            case "expires": return Tickets[p[2]].ExpiresMs.ToString(CultureInfo.InvariantCulture);
            case "mutate": Tickets[p[2]].Choices[0] = "changed"; return "";
            case "pending": return Flag(a.Pending(Tickets[p[2]], Time(p[3])));
            case "resolve": return a.Resolve(Tickets[p[2]], Time(p[3]), Payload(p[4]), p[5] == "1");
            case "report": return Flag(a.Report(Tickets[p[2]], Time(p[3]), p[4] == "1"));
            case "interrupt": a.Interrupt(); return "";
            case "summary": return a.MemorySummary();
            case "export": return a.ExportMemory();
            case "import": return Flag(a.ImportMemory(Payload(p[3]), Time(p[2])));
            case "clear": return Flag(a.ClearMemory(Time(p[2])));
            default: throw new InvalidOperationException("Unknown test call");
        }
    }

    public static void Main(string[] args)
    {
        var lines = File.ReadAllLines(args[0]);
        using (var output = new StreamWriter(args[1], false, new UTF8Encoding(false)))
            foreach (string line in lines)
                output.WriteLine(Convert.ToBase64String(Encoding.UTF8.GetBytes("." + Run(line.Split('\t')))));
        Console.WriteLine("STORY_OK " + lines.Length);
    }
}
