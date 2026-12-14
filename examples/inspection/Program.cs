using LSM.GameAI;

Console.OutputEncoding = System.Text.Encoding.UTF8;
if (Console.IsInputRedirected) Console.InputEncoding = System.Text.Encoding.UTF8;
bool chinese = args.Contains("--zh");
string Say(string en, string zh) => chinese ? zh : en;
if (args.Any(arg => arg is not ("--zh" or "--interactive")))
{
    Console.Error.WriteLine("Inspection [--zh] [--interactive]");
    return 2;
}

// The simulator supplies a filtered observation. There is no sensor or device connection.
static ObservedItem Crate(string id, long generation, float distance) =>
    new(id, generation, "Crate", ["flag"], [], ["crate", "周转箱"], distance);

const string Actor = "inspector";
long tick = 0, revision = 0;
TurnContext Observe(params ObservedItem[] visible) => new(Actor, ++revision, visible);
var far = Crate("bay_b", 1, 6);
var view = Observe(Crate("bay_a", 1, 2), far);
var world = new InteractionSession(1);
var commands = new LiveCommands(world, new Dictionary<string, string[]>
{
    ["flag"] = ["flag", "标记"]
}, strictReference: true);
var notes = new List<(long Epoch, string Id, long Generation)>();
string request = Say("Flag the nearest crate", "标记最近的周转箱");

// Check the host's current permissions and identity at both transitions.
string Allowed(Interaction action) =>
    action.Actor == view.Actor && action.Verb == "flag" &&
    view.Items.Any(item => item.Id == action.Target.Id &&
        item.Generation == action.Target.Generation && item.Verbs.Contains(action.Verb))
        ? "" : "unavailable";

bool AppendNote(Interaction action)
{
    if (Allowed(action) != "") return false;
    var note = (action.Epoch, action.Target.Id, action.Target.Generation);
    notes.Add(note);
    return notes[^1] == note;
}

bool Confirm(ScopedTurn shown) => commands.Confirm(shown, view, ++tick, Allowed);
bool Settle(ScopedTurn shown) => commands.Settle(shown, view, ++tick, Allowed, AppendNote);

static void Check(bool condition, string message)
{
    if (!condition) throw new InvalidOperationException(message);
}

ScopedTurn Preview(string expectedId)
{
    var shown = commands.Ask(request, view, ++tick);
    Check(shown.Route == "preview" && shown.CanConfirm && shown.Verb == "flag" &&
        shown.TargetId == expectedId, $"Expected {expectedId}, got {shown.Route}/{shown.Reason} {shown.TargetId}");
    var target = view.Items.Single(item => item.Id == shown.TargetId);
    Console.Write($"[{tick}] {shown.Route} {target.Id}@{target.Generation}");
    return shown;
}

void Accept(ScopedTurn shown)
{
    Check(Confirm(shown) && shown.Route == "running" && !shown.CanConfirm, "Acceptance failed");
    Check(notes.Count == 0, "Acceptance wrote a note before settlement");
    Console.Write(Say(" -> accepted", " -> 已接受") + $" ({shown.Route})");
}

void Result(string outcome, int count = 0)
{
    Check(notes.Count == count, $"Expected {count} notes, got {notes.Count}");
    Console.WriteLine($" -> {outcome} | {Say("notes", "记录数")}={notes.Count}");
}

try
{
    Console.WriteLine(Say("Warehouse simulation, in-memory notes only", "仓储仿真，仅写入内存日志"));
    Console.WriteLine($"bay_a@1 (2 m), bay_b@1 (6 m) | {request}");
    if (args.Contains("--interactive"))
    {
        var shown = Preview("bay_a");
        Console.Write(Say(" | Add this note? [y/N] ", " | 要记录此箱吗？[是/否] "));
        if (Console.ReadLine()?.Trim().ToLowerInvariant() is "y" or "yes" or "是")
        {
            Accept(shown);
            Check(Settle(shown) && notes.Single() == (1L, "bay_a", 1L), "Wrong note");
            Result(shown.Route, 1);
        }
        else
        {
            commands.Invalidate();
            Check(!shown.CanConfirm && !Confirm(shown), "Declined preview was accepted");
            Result(Say("declined", "已拒绝"));
        }
        return 0;
    }

    Console.WriteLine(Say("Replay with scripted operator decisions", "回放使用预设的操作员选择"));
    string vague = Say("Flag the crate", "标记周转箱");
    var choice = commands.Ask(vague, view, ++tick);
    Check(choice.Route == "clarify" && choice.Reason == "ambiguous" && !choice.CanConfirm,
        "Expected clarification between the two crates");
    Console.Write($"[{tick}] {vague}");
    Result($"{choice.Route}/{choice.Reason}");

    var replaced = Preview("bay_a");
    view = Observe(Crate("bay_a", 2, 2), far);
    Check(!Confirm(replaced) && replaced.Route == "stale", "Accepted a replacement crate");
    Result(Say("replaced by bay_a@2", "换成 bay_a@2") + $" -> {replaced.Route}");

    var lost = Preview("bay_a");
    Accept(lost);
    view = Observe(far);
    Check(!Settle(lost) && lost.Route == "stale", "Logged a vanished or substitute crate");
    Result(Say("lost sight of bay_a", "看不到 bay_a") + $" -> {lost.Route}");

    var withdrawn = Preview("bay_b");
    Accept(withdrawn);
    var stop = commands.Ask(Say("Cancel", "撤销"), view, ++tick);
    Check(stop.Route == "cancel" && !Settle(withdrawn), "Late settlement after withdrawal");
    Result(Say("operator withdrew", "操作员撤销") + $" ({stop.Route})");

    var previous = Preview("bay_b");
    Console.Write(Say(" -> repeated input -> ", " -> 重复输入 -> "));
    var latest = Preview("bay_b");
    Check(!Confirm(previous) && latest.CanConfirm, "Old approval crossed into a new request");
    Console.Write(Say(" -> old approval rejected", " -> 旧确认被拒"));
    Accept(latest);
    world.Reset(2);
    Check(!Settle(latest) && latest.Route == "stale" && latest.Reason == "reload", "Ticket survived reload");
    commands.Invalidate();
    Result(Say("reload", "读档") + $" -> {latest.Route}/{latest.Reason}");

    var fresh = Preview("bay_b");
    Accept(fresh);
    Check(!Confirm(fresh), "Duplicate approval succeeded");
    Check(Settle(fresh) && fresh.Route == "succeeded", "Note was not recorded");
    Check(!Settle(fresh) && notes.Single() == (2L, "bay_b", 1L), "Wrong or duplicate note");
    Result($"{fresh.Route} " + Say("(duplicate clicks ignored)", "（重复确认和写入均被拒绝）"), 1);
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine(Say("Replay failed", "仿真未通过") + $" | {error.Message}");
    return 1;
}
