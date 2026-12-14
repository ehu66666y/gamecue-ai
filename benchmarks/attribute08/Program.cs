using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text.Json;
using LSM.GameAI;

public sealed class Cell
{
    public string label { get; set; }
    public int? x { get; set; }
    public int? y { get; set; }
    public string[][] features { get; set; }
}

public sealed class Trial
{
    public string text { get; set; }
    public string kind { get; set; }
    public string lang { get; set; }
    public string noun { get; set; }
    public string[] prefixes { get; set; }
    public bool valid { get; set; }
    public bool timed { get; set; }
    public bool wire { get; set; }
    public Cell[] items { get; set; }
}

public sealed class Batch
{
    public int passes { get; set; }
    public Trial[] tasks { get; set; }
}


public sealed class Observation
{
    public int slot { get; set; }
    public string reason { get; set; }
    public string relation { get; set; }
    public int clues { get; set; }
    public int matches { get; set; }
    public bool immediate { get; set; }
    public bool corrected { get; set; }
    public int resolved { get; set; }
    public int[] scores { get; set; } = Array.Empty<int>();
    public int floor { get; set; }
    public int margin { get; set; }
    public bool[] checks { get; set; } = Array.Empty<bool>();
    public long[] us { get; set; } = Array.Empty<long>();
}

static class Program
{
    static int serial;

    static bool[] Snapshots(Trial t, ReviewRequest current, ReviewChoice[] offers, SceneCandidate[] rows,
        string[] nouns, ReviewVote ballot)
    {
        var foreign = new ReviewRequest(current.Id, current.Revision, current.Text, current.Lang,
            current.DeadlineMs, offers);
        var shorter = new SceneCandidate[rows.Length - 1];
        Array.Copy(rows, shorter, shorter.Length);
        var duplicate = (SceneCandidate[])rows.Clone();
        duplicate[0] = rows[1];
        var missing = (SceneCandidate[])rows.Clone();
        missing[0] = null;
        var sameFamily = new ReviewVote(current, "scene_reference", new int[rows.Length], 1, 1);
        var unbound = new SceneCandidate[rows.Length];
        for (int i = 0; i < rows.Length; i++)
        {
            var item = t.items[i];
            unbound[i] = new SceneCandidate(i + 1, item.features, item.x, item.y);
        }
        return new[]
        {
            AttributeEvidence.Vote(foreign, rows, nouns, t.prefixes) == null,
            AttributeEvidence.Vote(current, shorter, nouns, t.prefixes) == null,
            AttributeEvidence.Vote(current, duplicate, nouns, t.prefixes) == null,
            AttributeEvidence.Vote(current, unbound, nouns, t.prefixes) == null,
            AttributeEvidence.Vote(current, missing, nouns, t.prefixes) == null,
            ballot == null || ReviewPlan.Combine(foreign, new[] { ballot }, quorum: 1) == null,
            ballot == null || (ballot.Family == sameFamily.Family &&
                ReviewPlan.Combine(current, new[] { sameFamily, ballot }) == null)
        };
    }

    static int Probe(Trial t, Observation output)
    {
        int size = t.items.Length;
        var offers = new ReviewChoice[size];
        for (int i = 0; i < size; i++)
        {
            int rank = t.wire ? size - i : i + 1;
            offers[i] = new ReviewChoice("c" + (i + 1), t.items[rank - 1].label, t.kind, rank);
        }
        serial++;
        var current = new ReviewRequest(serial.ToString("x32"), serial, t.text, t.lang, 1000, offers);
        var rows = new SceneCandidate[size];
        foreach (var offer in offers)
        {
            var item = t.items[offer.Rank - 1];
            rows[offer.Rank - 1] = SceneReference.Publish(current, offer, item.features, item.x, item.y);
        }
        // A malformed publication cannot silently turn into an empty set of constraints.
        if (!t.valid) rows[0] = null;
        var nouns = new[] { t.noun };
        var vote = AttributeEvidence.Vote(current, rows, nouns, t.prefixes);
        int slot = -1;
        if (vote != null)
        {
            var plan = ReviewPlan.Combine(current, new[] { vote }, quorum: 1);
            if (plan == null || !t.valid) throw new InvalidDataException();
            if (plan.Next == "preview")
                slot = Array.Find(offers, offer => offer.Id == plan.ChoiceId).Rank - 1;
        }
        if (output == null) return slot;

        var result = t.valid ? AttributeEvidence.Resolve(t.text, rows, nouns, t.prefixes) : null;
        output.slot = slot;
        output.resolved = result?.Index ?? -1;
        output.reason = result?.Reason ?? (t.valid ? "no_evidence" : "invalid_layout");
        output.relation = result?.Relation ?? "";
        output.clues = result?.Clues ?? 0;
        output.matches = result?.Matches ?? 0;
        output.immediate = result?.Immediate ?? false;
        output.corrected = result?.Corrected ?? false;
        if (vote != null)
        {
            output.floor = vote.Floor;
            output.margin = vote.Margin;
            output.scores = new int[size];
            for (int i = 0; i < size; i++) output.scores[offers[i].Rank - 1] = vote.Scores[i];
        }
        if (t.timed) output.checks = Snapshots(t, current, offers, rows, nouns, vote);
        return slot;
    }

    static void Main()
    {
        var batch = JsonSerializer.Deserialize<Batch>(File.ReadAllText("tasks.json"));
        var observations = new List<Observation>();
        foreach (var trial in batch.tasks)
        {
            var row = new Observation();
            Probe(trial, row);
            if (trial.timed)
            {
                row.us = new long[batch.passes];
                for (int p = 0; p < batch.passes; p++)
                {
                    long start = Stopwatch.GetTimestamp();
                    int index = Probe(trial, null);
                    row.us[p] = (Stopwatch.GetTimestamp() - start) * 1000000 / Stopwatch.Frequency;
                    if (index != row.slot) throw new InvalidDataException();
                }
            }
            observations.Add(row);
        }
        File.WriteAllText("dotnet.json", JsonSerializer.Serialize(observations));
    }
}
