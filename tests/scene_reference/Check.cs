using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using LSM.GameAI;

public sealed class Row
{
    public int rank { get; set; }
    public int? x { get; set; }
    public int? y { get; set; }
    public string[][] features { get; set; }
}

public sealed class Example
{
    public bool evidence { get; set; }
    public bool anchors { get; set; }
    public string text { get; set; }
    public Row[] rows { get; set; }
    public string[] nouns { get; set; }
    public string[] prefixes { get; set; }
}

static class Check
{
    static void Require(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    static ReviewRequest Request(Example item, ReviewChoice[] choices = null)
    {
        int count = item.rows.Length;
        choices = choices ?? Enumerable.Range(1, count).Select(i =>
            new ReviewChoice("c" + i, "Public sample " + i, "inspect", count + 1 - i)).ToArray();
        return new ReviewRequest("0123456789abcdef0123456789abcdef", 7, item.text, "zh-CN", 500, choices);
    }

    static SceneCandidate[] Publish(Example item, ReviewRequest current) =>
        item.rows.Select(row => SceneReference.Publish(current, current.Choices[item.rows.Length - row.rank],
            row.features, row.x, row.y)).ToArray();

    static object[] Fields(SceneReferenceResult result) =>
        new object[] { result.Index, result.Reason, result.Relation, result.Clues,
            result.Matches, result.Immediate, result.Corrected };

    static object[] Run(Example item)
    {
        var current = Request(item);
        var ranked = Publish(item, current);
        var raw = item.rows.Select(row => new SceneCandidate(row.rank, row.features, row.x, row.y)).ToArray();
        SceneReferenceResult Resolve(string text, SceneCandidate[] rows, string[] nouns, string[] prefixes) =>
            item.evidence ? AttributeEvidence.Resolve(text, rows, nouns, prefixes, item.anchors) : SceneReference.Resolve(text, rows, nouns, prefixes);
        ReviewVote Vote(ReviewRequest r, SceneCandidate[] rows, string[] nouns, string[] prefixes) =>
            item.evidence ? AttributeEvidence.Vote(r, rows, nouns, prefixes, item.anchors) : SceneReference.Vote(r, rows, nouns, prefixes);
        var result = Resolve(item.text, ranked, item.nouns, item.prefixes);
        var local = Resolve(item.text, raw, item.nouns, item.prefixes);
        Require(Fields(result).SequenceEqual(Fields(local)), "Unbound diagnostics changed");
        Require(Vote(current, raw, item.nouns, item.prefixes) == null, "Unbound vote");
        var ballot = Vote(current, ranked, item.nouns, item.prefixes);
        if (result.Index < 0)
        {
            Require(ballot == null, "Abstention cast a vote");
            return Fields(result);
        }
        int slot = ranked.Length - 1 - result.Index;
        var scores = new int[ranked.Length];
        scores[slot] = 10000;
        Require(ballot != null && ballot.Request == current && ballot.Family == "scene_reference" &&
            ballot.Scores.SequenceEqual(scores) && ballot.Floor == 10000 && ballot.Margin == 10000,
            "Choice mapping failed");
        Require(ReviewPlan.Combine(current, new[] { ballot }).Next == "review", "Quorum bypass");
        Require(ReviewPlan.Combine(current, new[] { ballot, ballot }) == null, "Repeated family");
        var second = new ReviewVote(current, "independent", scores, 10000, 10000);
        var plan = ReviewPlan.Combine(current, new[] { ballot, second });
        if (scores.Length == 1) Require(plan.Next == "review", "Singleton became decisive");
        else
        {
            Require(plan.Next == "preview" && plan.ChoiceId == current.Choices[slot].Id, "Wrong preview");
            scores[slot] = 0;
            scores[(slot + 1) % scores.Length] = 10000;
            var opposing = new ReviewVote(current, "conflicting", scores, 10000, 10000);
            Require(ReviewPlan.Combine(current, new[] { ballot, opposing }).Disagreement, "Disagreement lost");
            Require(Vote(current, ranked.Reverse().ToArray(), item.nouns, item.prefixes) == null,
                "Unsorted vote");
        }
        var later = Request(item, current.Choices.ToArray());
        Require(Vote(later, ranked, item.nouns, item.prefixes) == null, "Reused observation");
        Require(ReviewPlan.Combine(later, new[] { ballot }) == null, "Reused ballot");
        return Fields(result);
    }

    static void InvalidInputs(Example item)
    {
        var words = new[] { new[] { "ochre", "赭石" } };
        var snapshot = new SceneCandidate(1, words);
        words[0][0] = "changed";
        string[] empty = Array.Empty<string>();
        Require(SceneReference.Resolve("ochre", new[] { snapshot }, empty).Index == 0, "Mutable alias group");
        void Reject(params SceneCandidate[] rows) =>
            Require(SceneReference.Resolve("ochre", rows, empty).Index == -1, "Invalid row succeeded");
        Reject();
        Reject(null);
        Reject((SceneCandidate)null);
        Reject(snapshot, snapshot);
        Reject(new SceneCandidate(1, null));
        Reject(new SceneCandidate(1, new[] { Array.Empty<string>() }));
        Reject(new SceneCandidate(1, new string[][] { null }));
        Reject(new SceneCandidate(1, new[] { new[] { "ochre", "bad\nterm" } }));
        Reject(new SceneCandidate(1, new[] { new[] { "ochre", "the" } }));
        Reject(new SceneCandidate(1, new[] { new[] { "ochre", new string('z', 49) } }));
        Reject(new SceneCandidate(1, new[] { Enumerable.Repeat("ochre", 9).ToArray() }));
        Reject(new SceneCandidate(1, Enumerable.Repeat(new[] { "ochre" }, 9).ToArray()));
        Reject(new SceneCandidate(1, new[] { new[] { "ochre" } }, null, 3));
        Reject(new SceneCandidate(1, new[] { new[] { "ochre" } }, int.MinValue, 0));
        Reject(Enumerable.Range(1, 9).Select(i => new SceneCandidate(i,
            new[] { new[] { i == 1 ? "ochre" : "neutral" } })).ToArray());
        Require(SceneReference.Resolve(null, new[] { snapshot }, empty).Reason == "invalid_text", "Null text");
        Require(SceneReference.Resolve(new string(' ', 256) + "ochre", new[] { snapshot }, empty)
            .Reason == "invalid_text", "Text overflow");
        var current = Request(item);
        var rows = Publish(item, current);
        Require(SceneReference.Publish(current, current.Choices[0], words, 1) == null, "Partial coordinates");
        Require(SceneReference.Publish(current, current.Choices[0], new[] { empty }) == null, "Empty group");
        Require(SceneReference.Publish(current, current.Choices[0], new[] { new string[] { null } }) == null,
            "Null alias");
        var malformed = new ReviewRequest("wrong-id", 1, item.text, "en", 50, current.Choices.ToArray());
        Require(SceneReference.Vote(malformed, Publish(item, malformed), item.nouns, item.prefixes) == null,
            "Invalid wire request");
        var invalidRanks = current.Choices.ToArray();
        invalidRanks[0] = new ReviewChoice("c1", "Public sample", "inspect", 0);
        var badRank = Request(item, invalidRanks);
        Require(SceneReference.Vote(badRank, Publish(item, badRank), item.nouns, item.prefixes) == null,
            "Invalid choice rank");
        Require(SceneReference.Publish(current, Request(item).Choices[0], words) == null, "Foreign choice");
        Require(SceneReference.Vote(current, rows.Skip(1).ToArray(), item.nouns, item.prefixes) == null, "Omission");
        rows[0] = rows[1];
        Require(SceneReference.Vote(current, rows, item.nouns, item.prefixes) == null, "Duplicate vote row");
    }

    static double Time(Action action)
    {
        for (int i = 0; i < 32; i++) action();
        var clock = Stopwatch.StartNew();
        for (int i = 0; i < 512; i++) action();
        return clock.Elapsed.TotalMilliseconds * 1000 / 512;
    }

    static void ShelfExample()
    {
        var brassDisk = new ReviewChoice("c1", "Brass disk", "inspect", 2);
        var glassRing = new ReviewChoice("c2", "Glass ring", "inspect", 3);
        var glassDisk = new ReviewChoice("c3", "Glass disk", "inspect", 1);
        var offers = new[] { glassRing, glassDisk, brassDisk };
        foreach (string text in new[] { "Inspect the one immediately above the brass disk", "检查黄铜圆片正上方的那个" })
        {
            var current = new ReviewRequest("0123456789abcdef0123456789abcdef", 4, text, "zh-CN", 500, offers);
            var vote = Shelf.Propose(current, brassDisk, glassRing, glassDisk);
            Require(vote.Scores.SequenceEqual(new[] { 10000, 0, 0 }), "Shelf proposed the wrong sample");
            Require(Shelf.Propose(current, brassDisk, glassRing, null) == null, "Incomplete shelf");
        }
    }

    static void Main()
    {
        var items = JsonSerializer.Deserialize<Example[]>(File.ReadAllText("cases.json"));
        var results = new List<object[]>();
        foreach (var item in items) results.Add(Run(item));
        var sample = items[0];
        InvalidInputs(sample);
        ShelfExample();
        var current = Request(sample);
        var rows = Publish(sample, current);
        double resolve_us = Time(() => SceneReference.Resolve(sample.text, rows, sample.nouns, sample.prefixes));
        double vote_us = Time(() => SceneReference.Vote(current, rows, sample.nouns, sample.prefixes));
        double publish_vote_us = Time(() =>
            SceneReference.Vote(current, Publish(sample, current), sample.nouns, sample.prefixes));
        File.WriteAllText("dotnet.json", JsonSerializer.Serialize(new { results, resolve_us, vote_us, publish_vote_us }));
    }
}
