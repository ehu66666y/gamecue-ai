using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Serialization;
using LSM.GameAI;

// No reference answer, group, case identifier or scoring callback enters either inference process.
internal sealed record Item(string Id, string Label);
internal sealed record World(string Id, string Kind, string Noun, Item[] Items);
internal sealed record Input(int Index, string World, string Text);
internal sealed record Batch(string Lang, World[] Worlds, Input[] Rows);
internal sealed record Outcome(string Route, string? Target, string Reason)
{
    internal static Outcome Read(ScopedTurn turn) => new(turn.Route,
        turn.Route == "preview" ? turn.TargetId : null, turn.Reason);
}

internal sealed class Scene
{
    private const string Actor = "porter";
    private readonly Perception _eyes = new(Actor, 1);
    private readonly ReviewCoordinator _review;
    private readonly ObservedItem[] _items;
    private readonly PerceptionFrame _frame;
    private readonly ScopedTurn _ticket;
    internal readonly Outcome Grammar;
    internal readonly int[] Scope;

    internal Scene(World room, string text)
    {
        var verbs = new Dictionary<string, string[]>
        {
            ["bring"] = ["bring", "拿来", "递给我"],
            ["inspect"] = ["inspect", "检查"]
        };
        _review = new ReviewCoordinator(new InteractionSession(1), _eyes, verbs, enableReview: true);
        _items = room.Items.Select(i => new ObservedItem(i.Id, 1, i.Label, [room.Kind], [],
            [room.Noun], distance: 1)).ToArray();
        _frame = Sample(1);
        _ticket = _review.Ask(text, _frame);
        Grammar = Outcome.Read(_ticket);
        var ids = _review.CandidateIds;
        Scope = Enumerable.Range(0, _items.Length).Where(i => ids.Contains(_items[i].Id)).ToArray();
        if (ids.Length != Scope.Length) throw new InvalidDataException();
    }

    private PerceptionFrame Sample(int sequence)
    {
        var entries = sequence == 1 ? _items : _items.Reverse().ToArray();
        var signals = entries.Select(i => Percept.Sight(i)).ToArray();
        var f = _eyes.Sample(Actor, 1, 1, sequence, sequence, signals, entries);
        if (!f.Valid || f.Items.Length != _items.Length) throw new InvalidDataException();
        return f;
    }

    internal bool Eligible => Grammar.Route == "clarify" && Grammar.Reason is "ambiguous" or "no_target"
        && Scope.Length >= 2;

    internal ReviewJob Start(string text, string lang, int[] order)
    {
        var options = order.Select(i => new ReviewOption(_items[i].Id, _items[i].Label)).ToArray();
        return _review.BeginReview(_ticket, _frame, text, lang, options, Program.DeadlineMs)
            ?? throw new InvalidDataException();
    }

    internal Outcome Finish(ReviewJob job, ReviewReply reply)
    {
        if (reply.Id != job.Request.Id || reply.Revision != job.Request.Revision)
            throw new InvalidDataException();
        var turn = _review.Finish(job, reply, Sample(2)) ?? throw new InvalidDataException();
        var prediction = Outcome.Read(turn);
        _review.Invalidate(); // No confirmation, game effect, or state carry-over between independent rows.
        return prediction;
    }
}

internal sealed class Trial(Batch batch, ITextEmbedder encoder, LoopbackReviewClient client, Pacer pacer)
{
    private readonly Dictionary<string, float[][]> _cache = new(StringComparer.Ordinal);
    private const int Floor = 7200, Margin = 500;
    private readonly Dictionary<string, World> _rooms = batch.Worlds.ToDictionary(w => w.Id);

    private float[][] Encode(string[] text)
    {
        var vectors = encoder.EmbedAsync(text, default).GetAwaiter().GetResult();
        if (vectors.Length != text.Length || vectors.Any(v => v.Length is < 1 or > 2048))
            throw new InvalidDataException();
        return vectors;
    }

    public object Measure(Input row)
    {
        World world = _rooms[row.World];
        long started = Stopwatch.GetTimestamp();
        var scene = new Scene(world, row.Text);
        long localUs = Program.Micros(started);
        object? review = scene.Eligible ? Evaluate(row, world, scene) : null;
        return new { row.Index, scene.Grammar, scene.Scope, localUs, review };
    }

    private object Evaluate(Input row, World world, Scene scene)
    {
        long start = Stopwatch.GetTimestamp();
        bool hit = _cache.TryGetValue(world.Id, out var vectors);
        if (vectors == null)
        {
            vectors = Encode(world.Items.Select(i => i.Label).ToArray());
            _cache.Add(world.Id, vectors);
        }
        long labelsUs = Program.Micros(start);
        start = Stopwatch.GetTimestamp();
        var query = Encode([row.Text])[0];
        long queryUs = Program.Micros(start);

        // Compute cosine scores once in source order. Rank stably, then use the exact same
        // ordered public labels and alias map in both the local vote and the reviewer.
        start = Stopwatch.GetTimestamp();
        var choices = scene.Scope.Select((index, i) => new ReviewChoice($"c{i + 1}",
            world.Items[index].Label, world.Kind, i + 1)).ToArray();
        var draft = new ReviewRequest(Guid.NewGuid().ToString("N"), 1, row.Text, batch.Lang,
            Program.DeadlineMs, choices);
        var vote = ReviewVote.Cosines(draft, "bge", query, scene.Scope.Select(i => vectors[i]).ToArray(),
            Floor, Margin) ?? throw new InvalidDataException();
        var ordered = Enumerable.Range(0, choices.Length).OrderByDescending(i => vote.Scores[i]).ToArray();
        var order = ordered.Select(i => scene.Scope[i]).ToArray();
        var rankedScores = ordered.Select(i => vote.Scores[i]).ToArray();
        long rankUs = Program.Micros(start);

        (ReviewJob Job, ReviewPlan Plan) Plan(Scene current, int quorum)
        {
            var job = current.Start(row.Text, batch.Lang, order);
            var bound = new ReviewVote(job.Request, "bge", rankedScores, Floor, Margin);
            var plan = ReviewPlan.Combine(job.Request, [bound], quorum) ?? throw new InvalidDataException();
            if (plan.Request.Choices.Where((c, i) => c.Id != $"c{i + 1}" || c.Rank != i + 1 ||
                c.Label != world.Items[order[i]].Label || c.Kind != world.Kind).Any())
                throw new InvalidDataException();
            return (job, plan);
        }

        long throttleUs = pacer.Wait();
        start = Stopwatch.GetTimestamp();
        var (job, plan) = Plan(scene, 1);
        long planUs = Program.Micros(start);
        string gate = plan.Reason;
        Outcome? bge = null;
        long? bgeUs = null, forkUs = null;
        if (plan.Next == "preview")
        {
            start = Stopwatch.GetTimestamp();
            var picked = job.DecideAsync(plan).GetAwaiter().GetResult();
            if (picked.Source != "ensemble" || picked.Decision != "preview" || picked.ChoiceId != "c1")
                throw new InvalidDataException();
            bge = scene.Finish(job, picked);
            bgeUs = Program.Micros(start);
            // The selective path ended locally. A fresh identical turn supplies the paired
            // all-review observation. Two required families, only one present, forces review.
            start = Stopwatch.GetTimestamp();
            var repeat = new Scene(world, row.Text);
            if (repeat.Grammar != scene.Grammar || !repeat.Scope.SequenceEqual(scene.Scope))
                throw new InvalidDataException();
            scene = repeat;
            (job, plan) = Plan(scene, 2);
            forkUs = Program.Micros(start);
        }
        if (plan.Next != "review") throw new InvalidDataException();
        start = Stopwatch.GetTimestamp();
        var answer = job.DecideAsync(plan, client).GetAwaiter().GetResult();
        long brokerUs = Program.Micros(start);
        pacer.Complete();
        start = Stopwatch.GetTimestamp();
        var reviewed = scene.Finish(job, answer);
        long finishUs = Program.Micros(start);
        return new
        {
            hit, dimension = query.Length, vote.Scores, order, gate, bge, reviewed,
            reply = new { answer.Source, answer.Decision, answer.ChoiceId, answer.Reason },
            labelsUs, queryUs, rankUs, planUs, bgeUs, forkUs, throttleUs, brokerUs, finishUs
        };
    }
}

internal static class Program
{
    internal const int DeadlineMs = 10000;
    internal static long Micros(long start) => (Stopwatch.GetElapsedTime(start).Ticks + 9) / 10;
    private static readonly JsonSerializerOptions Json = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        AllowDuplicateProperties = false,
        RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true,
        MaxDepth = 12
    };

    public static int Main()
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        string Get(string key) => Environment.GetEnvironmentVariable("ADVICE08_" + key)
            ?? throw new InvalidDataException();
        int position = -1;
        try
        {
            var batch = JsonSerializer.Deserialize<Batch>(File.ReadAllBytes("batch.json"), Json)
                ?? throw new InvalidDataException();
            using var host = new NativeHost();
            long start = Stopwatch.GetTimestamp();
            host.Verify(Get("DLLS"), Get("WEIGHTS"), batch.Lang);
            long verifyUs = Micros(start);
            start = Stopwatch.GetTimestamp();
            var encoder = host.Open(Get("DLLS"), Get("WEIGHTS"));
            long openUs = Micros(start);
            using var client = new LoopbackReviewClient(int.Parse(Get("PORT")), Get("TOKEN"));
            var pacer = new Pacer("budget.json");
            var trial = new Trial(batch, encoder, client, pacer);
            var rows = new List<object>();
            foreach (var row in batch.Rows)
            {
                position = row.Index;
                rows.Add(trial.Measure(row));
            }
            pacer.Save();
            var run = new { batch.Lang, verifyUs, openUs, rows };
            File.WriteAllBytes("measured.json", JsonSerializer.SerializeToUtf8Bytes(run, Json));
            return 0;
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            Console.Error.WriteLine($"Worker failed at row {position} ({error.GetType().Name}).");
            return 2;
        }
    }
}
