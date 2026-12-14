using LSM.GameAI;

// Two public fixtures for learning the API. This tests no complex data or physical devices.
var world = new InteractionSession(1);
var eyes = new Perception("guide", 1);
var turns = new ReviewCoordinator(world, eyes,
    new Dictionary<string, string[]> { ["scan"] = ["scan", "扫描"] }, enableReview: true);
ObservedItem[] visible =
[
    new("bay.a", 1, "Blue terminal at window", ["scan"], ["hue.blue"], ["terminal", "终端"], 2),
    new("bay.b", 1, "Amber terminal at door", ["scan"], ["hue.amber"], ["terminal", "终端"], 2)
];
long tick = 0;
PerceptionFrame Observe()
{
    tick++;
    // In a game, check permission independently of sight and advance sequence even within a tick.
    var frame = eyes.Sample("guide", 1, 1, tick, tick, visible.Select(x => Percept.Sight(x)).ToArray(), visible);
    if (!frame.Valid)
    {
        turns.Invalidate();
        Console.Error.WriteLine($"Observation rejected ({frame.Reason})");
    }
    return frame;
}

// Tiny location features for the example. Inject a real host encoder at the same call site.
static float[] Encode(string text) => [1, text.Contains("window") ? 2 : 0, text.Contains("door") ? 2 : 0];

string Guard(Interaction action) =>
    action.Actor == "guide" && action.Verb == "scan" && visible.Any(x => x.Id == action.Target.Id &&
        x.Generation == action.Target.Generation && x.Verbs.Contains(action.Verb)) ? "" : "unavailable";
var notes = new List<string>();
bool Record(Interaction action)
{
    notes.Add(action.Target.Id);
    return notes[^1] == action.Target.Id;
}

// Scripted UI events. In a game bind Confirm to a fresh player press on the displayed preview.
var fake = new ExampleReviewer();
const string FullLine = "Scan the amber terminal at the door";
const string ShortLine = "Scan the amber terminal";
var shown = await TerminalReview.ProposeAsync(turns, Observe, FullLine, Encode, fake, FullLine);
Check(shown is { CanConfirm: true, TargetId: "bay.b", Reason: "consensus" } && fake.Calls == 0,
    "Local agreement -> amber preview, no service call");
// Text withdrawal with a valid frame. A separate Stop button calls turns.Invalidate() immediately.
Check(turns.Ask("stop", Observe()).Route == "cancel" && !turns.Confirm(shown, Observe(), Guard) &&
    !turns.Settle(shown, Observe(), Guard, Record) && notes.Count == 0, "Stop -> old receipt rejected");

var missing = await TerminalReview.ProposeAsync(turns, Observe, ShortLine, Encode);
var privateTurn = await TerminalReview.ProposeAsync(turns, Observe, "扫描琥珀色终端", Encode, fake, language: "zh");
Check(missing is { Route: "clarify", Reason: "unavailable", CanConfirm: false } &&
    privateTurn is { Route: "clarify", Reason: "unavailable", CanConfirm: false } && fake.Calls == 0,
    "Missing service or permission -> clarify");
var reviewed = await TerminalReview.ProposeAsync(turns, Observe, ShortLine, Encode, fake, ShortLine);
Check(reviewed is { CanConfirm: true, TargetId: "bay.b", Reason: "reviewed" } &&
    fake.Calls == 1 && notes.Count == 0, "Offline callback -> amber preview only");
Check(turns.Confirm(reviewed, Observe(), Guard) && notes.Count == 0 &&
    turns.Settle(reviewed, Observe(), Guard, Record) && !turns.Settle(reviewed, Observe(), Guard, Record) &&
    notes.SequenceEqual(["bay.b"]), "Simulated player confirmation -> one note, replay rejected");
var obscured = await TerminalReview.ProposeAsync(turns, Observe, FullLine, Encode);
visible = [visible[0]];
Check(obscured is { CanConfirm: true } && !turns.Confirm(obscured, Observe(), Guard) && notes.Count == 1,
    "Target leaves view -> confirmation rejected");

static void Check(bool ok, string message)
{
    if (!ok) throw new InvalidOperationException(message);
    Console.WriteLine(message);
}

static class TerminalReview
{
    // One synonym group per public property. Look up only tags on this turn's offered item.
    static readonly Dictionary<string, string[]> ColorNames = new(StringComparer.Ordinal)
    {
        ["hue.blue"] = ["blue", "蓝色"],
        ["hue.amber"] = ["amber", "琥珀色"]
    };

    static string[][] ColorFeatures(ObservedItem item) =>
        item.Tags.Where(ColorNames.ContainsKey).Select(tag => ColorNames[tag]).ToArray();

    // Enter and resume on the host's game thread. A null result belongs to an obsolete turn.
    public static async Task<ScopedTurn?> ProposeAsync(ReviewCoordinator turns, Func<PerceptionFrame> observe,
        string input, Func<string, float[]> encode, IReviewTransport? service = null, string? approvedText = null,
        string language = "en")
    {
        var frame = observe();
        var local = turns.Ask(input, frame);
        var ids = turns.CandidateIds;
        if (local.Route != "clarify" || ids.Length < 2) return local;

        var offered = frame.Items.Where(x => ids.Contains(x.Id)).ToArray();
        var options = offered.Select(x => new ReviewOption(x.Id, x.Label)).ToArray();
        // Keep raw input local. Only the host may approve a redacted line for the service.
        if (string.IsNullOrWhiteSpace(approvedText)) service = null;
        var job = turns.BeginReview(local, frame, service == null ? input : approvedText!, language, options, 3000);
        if (job == null) return turns.Current;

        // Keep all arrays in the original choice order.
        var q = job.Request;
        var rows = q.Choices.Select(c =>
            SceneReference.Publish(q, c, ColorFeatures(offered[c.Rank - 1]))).ToArray();
        var color = AttributeEvidence.Vote(q, rows, ["terminal", "终端"], ["scan", "扫描"]);
        var location = ReviewVote.Cosines(q, "location", encode(q.Text),
            q.Choices.Select(c => encode(c.Label)).ToArray(), floor: 9000, margin: 1000);
        var plan = ReviewPlan.Combine(q, [color, location]);
        var reply = await job.DecideAsync(plan, service);
        return job.Cancellation.IsCancellationRequested ? null : turns.Finish(job, reply, observe());
    }
}

// Stand-in for the broker. The source tag emulates a wire reply. No model or socket is used.
sealed class ExampleReviewer : IReviewTransport
{
    public int Calls { get; private set; }
    public async Task<ReviewReply> ReviewAsync(ReviewRequest q, CancellationToken stop)
    {
        Calls++;
        await Task.Yield();
        stop.ThrowIfCancellationRequested();
        var pick = q.Choices.Single(c => c.Rank == 1); // Echo the rank hint solely to exercise the callback.
        return new ReviewReply(q.Id, q.Revision, "preview", pick.Id, "gguf", "ok");
    }
}
