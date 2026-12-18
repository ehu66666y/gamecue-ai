# Highlight one answer to “nearest to it”

[简体中文](README.zh-CN.md) · [Review Skill](../../skills/gamecue-review/SKILL.md) · [Reference contract](../Developer/DevKit/reference/README.md) · [Back to 1.0](../README.md)

Two umbrellas sit under an awning. The player asks for the one “nearest to it.” If “it” might mean the bench or the tree, the game displays both landmarks. With a further cue such as “Use the seat by the door as the landmark,” a reviewer can highlight the bench. After the player picks a landmark, the game computes the nearest umbrella. A tie can open a second question. **A hint never selects, confirms or executes.**

This optional source adapter ships separately from the kit and defaults to off. It accepts only a live `which_reference` or `which_object` question with two to eight choices from its own `ReferencePort`. It leaves other commands, idle chat, cancellation and the Stock Desk example alone.

## Try it offline

At the repository root, use Python 3.11+ and .NET 10. Skip the first line if you already built the matching kit.

```sh
python -I -B -S -X utf8 next/build.py --out .artifacts/edge10
python -I -B -S -X utf8 next/advice/check.py --kit .artifacts/edge10
python -I -B -S -X utf8 next/advice/records.py
```

The second command compiles a scratch copy and tests a simulated reviewer, default refusal, label filtering, expiry, interruption and explicit confirmation. Add `--engine <Godot-console>`, `--editor <Unity.exe>` or `--out <new-report-path>` as needed. The Unity option uses the bundled compiler and Mono only. The last command checks both archived records and source digests. No weights or credentials are needed.

## Connect a menu

1. Use a working copy of the generated `DevKit`. Compile [ReferenceAdvice.cs](../Developer/advice/ReferenceAdvice.cs) in the same assembly as `CSharp/Runtime`, or copy [reference_advice.gd](../Developer/advice/reference_advice.gd) into `Godot/addons/gamecue_reader` and keep both add-ons and the speech file. Leave the verified kit untouched.
2. Give each actor one exclusive reader. Construct on the game thread with the usual observation, guard and apply-and-verify callbacks. Use `new ReferenceAdvice(reader, observe, check, applyAndVerify, enableAdvice: true)` or `Advice.new(reader, observe, check, apply_and_verify, true)`. Use monotonic game ticks.
3. Call `Ask/ask` and bind the original question to the buttons. Approve the meaning of the line and every public label before sending them. Without consent, skip review. Keep the ID map, save data and hidden entities in the game. Check for duplicate or visually similar labels and embedded identifiers yourself. Unicode folding differs by host and these checks cannot redact private text for you.
4. Display the full menu first. In these callback fragments the game supplies `votesFor`, `votes_for` and the highlight functions. Score the current choices in order. Calibrate the floor and margin per evidence family. Multiple quantizations of one model count as a single family. The default quorum is two families. If no local scores are available, leave the question open or use an explicitly authorized `QueryAsync/query` instead. Dispatch at most once per question.

### C#

```csharp
// Inside a game-thread callback with the original clarification still visible.
var request = port.BeginReview(shown, tick, approvedLine, "en", labelForId, 1000);
if (request != null)
{
    pendingQuestion = shown;
    pendingRequest = request;
    pendingTask = port.DecideAsync(request, votesFor(request), tick, optionalClient);
}
```

```csharp
// On the game thread each tick. A completed task never selects an item.
port.Expire(tick);
if (shown != port.Pending) CloseOnlyThisMenu(shown);
if (pendingTask != null && pendingTask.IsCompleted)
{
    int row = pendingTask.Status == System.Threading.Tasks.TaskStatus.RanToCompletion
        ? port.Finish(pendingRequest, pendingTask.Result, tick) : -1;
    if (pendingQuestion == port.Pending) HighlightOnly(row);
    pendingTask = null;
}
```

### Godot 4.8

```gdscript
func show_hint(question: Dictionary, public_text: String, labels: Dictionary) -> void:
    var request := port.begin_review(question, tick, public_text, "en", labels, 1000)
    if request.is_empty():
        return
    var done := await port.decide(request, votes_for(request), tick, optional_client)
    var row := port.finish(request, done, tick)
    if is_same(question, port.pending()):
        highlight_only(row)
```

Poll `Expire/expire` while the question is displayed, including after completion or when no job started. Close that menu if the question identity changes. A timeout alone leaves the same question available. Cancellation handlers must return immediately. In Godot, keep updating the scene member `tick` while awaiting completion. A result of `-1` clears the hint. Keep every option clickable. Pass the original question and the player's choice to `Select/select`. For a resulting preview call `Confirm/confirm` only after a separate affirmative input. At arrival, settle the exact confirmed preview once with `Settle/settle`. On a correction, withdrawal, lost permission or visibility, scene change or input takeover, call `Stop/stop`, clear pending references and remove any highlight. Rebuild after a save load. See the full [C#](Checks.cs) and [Godot](checks.gd) exercises.

## When did the model help?

[Offline record](records14/offline.json) · [Local Qwen record](records14/local.json) · [Broker setup](../../docs/REVIEW.md)

| Windows x64 CPU | Explicit request 1 | Explicit request 2 | Underspecified |
| --- | --- | --- | --- |
| .NET 10 | Correct hint, 475 ms | Clarify, 471 ms | Clarify, 474 ms |
| Godot 4.8 | Correct hint, 551 ms | Correct hint, 544 ms | Clarify, 523 ms |
| Unity 2022.3 Mono | Correct hint, 658 ms | Clarify, 639 ms | Clarify, 584 ms |

On each host the broker also declined three questions early and the host cancelled a seventh request in flight. Never rewrite a question into an order to bypass refusal. The model had no write authority. Both C# runs used the same prompts. Godot used different objects and wording. Each cell is one round trip. These observations cannot rank engines or estimate model accuracy. Review was off for the 704 scored inputs.

On Windows x64 with verified dependencies, add `--local --native-dir <CPU-library-directory> --gguf <model-file>` to `check.py` for a temporary loopback broker. This probe pins Qwen2.5-0.5B-Instruct Q4_K_M and checks its digest. A game can configure [local, private LAN or hosted review](../../docs/COORDINATION.md). Remote services were outside this test. Keep credentials on the trusted server.

### What changed in Preview 14

These are the current results under concurrent test load. The [earlier offline](records13/offline.json) and [local](records13/local.json) records preserve the previous timings. Review completion, a disabled reviewer or a timeout used to leave a stale menu visible when the simulation moved on. The host now refreshes the same pending question until it actually closes. Checks cover a world clock that advances before or inside an observation callback. A timeout by itself still permits a manual choice. The [runtime files](../Developer/advice/README.md) are included when building the developer kit.
