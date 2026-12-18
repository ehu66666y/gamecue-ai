using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using LSM.GameAI;

static class RecollectionChecks
{
    static GestureRecollection actor;
    static readonly Dictionary<string, StoryAdvisor.Ticket> Tickets = new Dictionary<string, StoryAdvisor.Ticket>();
    static long Time(string s) => long.Parse(s, CultureInfo.InvariantCulture);
    static string Flag(bool b) => b ? "1" : "0";
    static string[] Ids(string s) => s == "" ? Array.Empty<string>() : s.Split(',');
    static string Decode(string s) => Encoding.UTF8.GetString(Convert.FromBase64String(s)).Substring(1);

    static string Run(string[] p)
    {
        switch (p[0])
        {
            case "new":
                var ids = Ids(p[1]);
                var keys = Ids(p[2]);
                try
                {
                    actor = new GestureRecollection("school", "slot3", "tutor", ids, keys,
                        p[3] == "1", Ids(p[4]));
                    ids[0] = "edited";
                    if (keys.Length > 0) keys[0] = "edited";
                    return "1";
                }
                catch (ArgumentException) { return "0"; }
            case "instructions": return StoryAdvisor.Instructions;
            case "update": return Flag(actor.Update(Time(p[1]), p[2], p[3], p[4], p[5],
                p[6] == "1", p[7] == "1", p[8] == "1"));
            case "observe": return Flag(actor.Observe(Time(p[1]), p[2]));
            case "request":
                Tickets[p[1]] = actor.Request(Time(p[2]), (int)Time(p[3]));
                return Flag(Tickets[p[1]] != null);
            case "mutate": Tickets[p[1]].Choices[0] = "edited"; return "";
            case "prompt": return actor.Prompt(Tickets[p[1]], Time(p[2]));
            case "raw": return Tickets[p[1]].Prompt;
            case "pending": return Flag(actor.Pending(Tickets[p[1]], Time(p[2])));
            case "resolve": return actor.Resolve(Tickets[p[1]], Time(p[2]), Decode(p[3]), p[4] == "1", p[5] == "1");
            case "report": return Flag(actor.Report(Tickets[p[1]], Time(p[2]), p[3] == "1"));
            case "interrupt": actor.Interrupt(); return "";
            case "trends": return actor.ExportTrends();
            case "memory": return actor.ExportMemory();
            case "import": return Flag(actor.ImportMemory(Decode(p[2]), Decode(p[3]), Time(p[1])));
            case "clear": return Flag(actor.ClearMemory(Time(p[1])));
            default: throw new InvalidOperationException(p[0]);
        }
    }

    public static void Main(string[] args)
    {
        int count = 0;
        using (var writer = new StreamWriter(args[1], false, new UTF8Encoding(false)))
            foreach (string line in File.ReadLines(args[0]))
            {
                writer.WriteLine(Convert.ToBase64String(Encoding.UTF8.GetBytes("." + Run(line.Split('\t')))));
                ++count;
            }
        Console.WriteLine("RECOLLECTION_OK " + count);
    }
}
