using System;
using System.IO;
using System.Collections.Generic;
using LSM.GameAI;

static class Probe
{
    static string[] List(string raw) => raw.Length == 0 ? Array.Empty<string>() : raw.Split(',');

    static void Main()
    {
        var models = new Dictionary<string, GestureHabits>();
#if DIRECTION
        bool tested = false;
#endif
        foreach (string line in File.ReadLines("rows.tsv"))
        {
            var p = line.Split('\t');
            string key = p[0] + "/" + p[1];
            if (!models.TryGetValue(key, out var model))
            {
                var catalog = List(p[1]);
                model = new GestureHabits(File.ReadAllText(p[0] + ".gch"), catalog);
                models.Add(key, model);
                if (catalog.Length > 0) catalog[0] = "mutated";
            }
            var scores = model.Scores(p[2], p[3], p[4], List(p[5]), List(p[6]), p[7], List(p[8]));
            if (scores.Count > 1 || !model.Ready && scores.Count != 0)
                throw new Exception("Profile returned invalid scores");
            string result = "still|0";
            foreach (var offer in scores)
            {
                if (offer.Value < 1 || offer.Value > 1000 || Array.IndexOf(List(p[1]), offer.Key) < 0)
                    throw new Exception("Unknown offer");
                var advice = new StoryAdvisor("stage", "save", "actor", new[] { offer.Key });
                if (!advice.Update(0, "hall", p[2], p[3], p[4])) throw new Exception("Frame rejected");
                var ticket = advice.Request(0);
                if (ticket == null || advice.Resolve(ticket, 1, "{\"choice\":0}", true) != "" ||
                    advice.Report(ticket, 2, true)) throw new Exception("Veto ignored");
#if DIRECTION
                if (!tested)
                {
                    Integration.Run(List(p[1]), p, scores, offer.Key);
                    Console.WriteLine("DIRECTION_OK");
                    tested = true;
                }
#endif
                result = offer.Key + "|" + offer.Value;
            }
            Console.WriteLine("H|" + (model.Ready ? 1 : 0) + "|" + result);
        }
    }
}
