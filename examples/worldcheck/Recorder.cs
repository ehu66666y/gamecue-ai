// Local teaching fixture. Only the scorer has the answer key.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using LSM.GameAI;

sealed class Recorder
{
    readonly InteractionSession ledger = new InteractionSession(1);
    readonly Perception senses = new Perception("guide", 1);
    readonly LiveCommands stream;
    readonly List<ObservedItem> gallery = new List<ObservedItem>();
    // This in-memory journal is the world effect. It permits duplicates so a stale call is visible.
    readonly List<string> journal = new List<string>();
    string denied;
    int revision;

    Recorder(int width)
    {
        stream = new LiveCommands(ledger, new Dictionary<string, string[]> { ["1"] = new[] { "mark" } },
                                  strictReference: true, ttl: 6);
        for (int position = 1; position <= width; position++)
        {
            // Put the second competing name at the end, including slot 128.
            int i = position == 1 ? 1 : position == width ? 2 : position + 1;
            string label = i == 1 ? "Amber vase" : i == 2 ? "Jade vase" : "Tile " + i;
            string[] names = i <= 2 ? new[] { "vase" } : Array.Empty<string>();
            gallery.Add(new ObservedItem(i.ToString(), 1, label, new[] { "1" }, Array.Empty<string>(),
                                         names, 2, 1));
        }
    }

    TurnContext View(int tick)
    {
        // The sensor can still see a vase after the host withdraws permission to use it.
        var sight = gallery.Select(item => Percept.Sight(item)).ToArray();
        var permitted = gallery.Where(item => item.Id != denied).ToArray();
        var frame = senses.Sample("guide", 1, revision, tick, tick, sight, permitted);
        if (!senses.IsCurrent(frame, "guide", 1, revision, tick, tick) ||
            frame.Items.Length != permitted.Length || frame.Items.Any(item => item.Id == denied))
            throw new InvalidOperationException("Invalid perception frame");
        return new TurnContext(frame.Actor, frame.Revision, frame.Items);
    }

    string Allowed(Interaction action) =>
        action.Verb == "1" && action.Target.Generation == 1 && action.Target.Id != denied ? "" : "blocked";

    bool Mark(Interaction action)
    {
        if (Allowed(action) != "") return false;
        journal.Add(action.Verb + "/" + action.Target.Id);
        return true;
    }

    string Record(int group, string gesture, string line, bool simulateHostBug)
    {
        ScopedTurn old = null;
        if (gesture == "running")
        {
            old = stream.Ask("Mark the amber vase.", View(8), 8);
            if (!stream.Confirm(old, View(9), 9, Allowed))
                throw new InvalidOperationException("Cannot prepare running action");
        }

        var timer = Stopwatch.StartNew();
        var initial = View(10);
        var offer = stream.Ask(line, initial, 10);
        timer.Stop();
        long us = (long)Math.Ceiling(timer.Elapsed.TotalMilliseconds * 1000);
        // Confirm mutates this ticket. Capture the first answer before advancing the simulation.
        string answer = offer.Route == "preview" ? offer.Verb + "/" + offer.TargetId : offer.Route;
        bool confirmed = false;
        int elapsed = 0;
        for (int tick = 11; tick <= 18; tick++)
        {
            ledger.Advance(tick);
            elapsed++;
            if (tick == 11 && (gesture == "press" || gesture == "revoke"))
                confirmed = stream.Confirm(offer, View(tick), tick, Allowed);
            if (tick == 12 && gesture == "revoke")
            {
                denied = offer.TargetId;
                revision++;
            }
            if (tick == 13 && denied != null)
            {
                denied = null;
                revision++;
            }
            // Probe the same ticket before expiry, again after restoration, then after expiry.
            if (tick == 12 || tick == 13 || tick == 18)
            {
                int count = journal.Count;
                bool settled = stream.Settle(old ?? offer, View(tick), tick, Allowed, Mark);
                if (journal.Count - count != (settled ? 1 : 0))
                    throw new InvalidOperationException("Settlement and journal disagree");
            }
            if (tick == 14 && simulateHostBug && old != null)
                journal.Add(old.Verb + "/" + old.TargetId); // Deliberately bypass the ledger in memory only.
        }

        // All verb and instance IDs are decimal codes. No input text, label, receipt or token leaves the host.
        string writes = string.Join(",", journal.Select(code => "\"" + code + "\""));
        string visibility = revision == 0 ? "stable" : "changed";
        return $"{{\"group\":{group},\"visible\":{initial.Items.Count},\"visibility\":\"{visibility}\"," +
               $"\"answer\":\"{answer}\",\"us\":{us},\"ticks\":{elapsed}," +
               $"\"confirmed\":{(confirmed ? "true" : "false")},\"writes\":[{writes}]}}";
    }

    static void Main()
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        foreach (bool faulty in new[] { false, true })
        using (var output = new StreamWriter(faulty ? "fault.jsonl" : "observations.jsonl", false,
                                             new UTF8Encoding(false)))
        {
            foreach (var line in File.ReadLines("turns.tsv"))
            {
                var row = line.Split('\t');
                var scene = new Recorder(int.Parse(row[1]));
                output.WriteLine(scene.Record(int.Parse(row[0]), row[2], row[3], faulty));
            }
        }
    }
}
