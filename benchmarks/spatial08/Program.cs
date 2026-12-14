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
    public Cell[] items { get; set; }
}

public sealed class Batch
{
    public int passes { get; set; }
    public Trial[] tasks { get; set; }
}

static class Program
{
    static int serial;

    // Make a new host request on every pass. No data from another observation can vote.
    static int Probe(Trial trial, bool reversed, bool diagnose, out SceneReferenceResult evidence)
    {
        int size = trial.items.Length;
        var offers = new ReviewChoice[size];
        for (int i = 0; i < size; i++)
        {
            var cell = trial.items[reversed ? size - 1 - i : i];
            offers[i] = new ReviewChoice("c" + (i + 1), cell.label, trial.kind, i + 1);
        }
        serial++;
        var current = new ReviewRequest(serial.ToString("x32"), serial, trial.text, trial.lang, 1000, offers);
        var rows = new SceneCandidate[size];
        for (int i = 0; i < size; i++)
        {
            var cell = trial.items[reversed ? size - 1 - i : i];
            rows[i] = SceneReference.Publish(current, offers[i], cell.features, cell.x, cell.y);
        }
        evidence = null;
        if (!trial.valid) return -1;
        var nouns = new[] { trial.noun };
        var ballot = SceneReference.Vote(current, rows, nouns, trial.prefixes);
        int index = -1;
        if (ballot != null)
        {
            // One-family counterfactual for measurement only. There is no action coordinator here.
            var plan = ReviewPlan.Combine(current, new[] { ballot }, quorum: 1);
            if (plan == null || plan.Next != "preview") throw new InvalidDataException();
            index = Array.FindIndex(offers, offer => offer.Id == plan.ChoiceId);
            if (index < 0) throw new InvalidDataException();
        }
        if (diagnose)
        {
            evidence = SceneReference.Resolve(current.Text, rows, nouns, trial.prefixes);
            if (index != evidence.Index) throw new InvalidDataException();
        }
        return index;
    }

    static void Main()
    {
        var batch = JsonSerializer.Deserialize<Batch>(File.ReadAllText("tasks.json"));
        var observations = new List<object>();
        foreach (var trial in batch.tasks)
        {
            int slot = Probe(trial, false, true, out var result);
            int reverse = Probe(trial, true, false, out _);
            var us = new long[batch.passes];
            for (int pass = 0; pass < batch.passes; pass++)
            {
                long start = Stopwatch.GetTimestamp();
                int index = Probe(trial, false, false, out _);
                us[pass] = (Stopwatch.GetTimestamp() - start) * 1000000 / Stopwatch.Frequency;
                if (index != slot) throw new InvalidDataException();
            }
            observations.Add(new
            {
                slot, reverse, us, reason = result?.Reason ?? "invalid_layout",
                relation = result?.Relation ?? "", clues = result?.Clues ?? 0,
                matches = result?.Matches ?? 0, immediate = result?.Immediate ?? false,
                corrected = result?.Corrected ?? false
            });
        }
        File.WriteAllText("dotnet.json", JsonSerializer.Serialize(observations));
    }
}
