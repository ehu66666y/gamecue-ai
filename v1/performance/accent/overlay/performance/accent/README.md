# Ask about a single gesture

[简体中文](README.zh-CN.md) · [Performance](../README.md) · [Story worker](../../DevKit/stage/README.md)

Use Accent when the game has already picked **one optional cosmetic gesture** and wants a second opinion on emphasis. It runs on the packaged Windows x64 CPU worker. The native worker already scores Yes and No for a single candidate. Accent gives that vote a shorter description with the current speaking beat and tone at the end. It can change the vote. Test the effect on your own timing and material.

## Opt in at startup

Use one startup call per worker. Pass a trusted absolute installation directory and the expected executable SHA-256 from your build. The digest argument is optional, as in `Start`. If omitted, the worker reads the local sidecar. Godot can also locate `GameCueStory` in the editor project or beside the exported game when the directory is empty.

```csharp
// Once, during warmup. Keep the worker for the life of the scene.
var worker = new LSM.GameAI.StoryWorker();
bool launched = worker.StartAccent(directory, expectedSha256);

// Later, with the original ticket and remaining host budget.
int job = worker.Ready
    ? worker.Submit(LSM.GameAI.StoryAdvisor.Instructions, ticket.Prompt,
                    ticket.Choices.Length, remainingMs)
    : 0;
```

```gdscript
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var worker := Worker.new()

func warmup(directory: String, expected_sha256: String) -> bool:
	return worker.start_accent(directory, expected_sha256)

func submit_ticket(ticket: Advisor.Ticket, remaining_ms: int) -> int:
	if not worker.ready:
		return 0
	return worker.submit(Advisor.INSTRUCTIONS, ticket.prompt, ticket.choices.size(), remaining_ms)
```

A successful launch starts the thread. Readiness follows loading. Submit only a live ticket with 1–30000 ms left. A zero job means no submission. For an accepted job, keep the same ticket. Poll with `PollJob(job)` / `poll_job(job)`, cancel with `CancelJob(job)` / `cancel_job(job)` and always `Close()` / `close()` on exit, including during warmup. The existing performance controller handles submission and polling when it owns the job. Give it the started worker and leave those calls to it.

When copying individual runtime sources, include `StoryAdvisor`, `StoryWorker` and `LocalStoryWire` together. In Godot the corresponding files are `story_advisor.gd`, `story_worker.gd` and `local_story_wire.gd`.

## Nominate one pose with GesturePerformance

Use `BeginCue` when the game knows which gesture fits the actor. For example, a guide may raise one finger when explaining a rule. The reviewer can decline that gesture. It cannot substitute a nod. Use the normal `Begin` if the habit scorer should choose the candidate.

```csharp
var priority = new System.Collections.Generic.Dictionary<string, int> {
    { "index_raise", handBusy ? 0 : 900 }, { "small_nod", 1000 }
};
var ticket = actor.BeginCue(worker, nowMs, frame, "index_raise", priority, remainingMs, "two_beats");
```

```gdscript
var priority := {"index_raise": 0 if hand_busy else 900, "small_nod": 1000}
var ticket := actor.begin_cue(worker, now_ms, frame, "index_raise", priority, remaining_ms, "two_beats")
```

The last parameter is an optional observation marker. A cue is a case-sensitive catalog ID. It replaces only the proposal scores. The host must also grant the cue a priority of 1–1000. Missing or zero permission yields `blocked`. A malformed ID or priority map yields `invalid`. Duration limits, eligibility and cooldowns still apply. `LocalOnly` must be false and the reviewer must be ready. Otherwise an eligible cue returns no ticket with `unavailable`. You can use a normal worker, a provider or the Windows Accent worker. Only `StartAccent` changes the instructions and prompt.

The controller submits the offer itself. Keep the original ticket for `Tick` and `ConfirmVisible`. A repeated onset returns null and never extends the deadline. Keep the first ticket while its status is active. Changing the cue, revoking permission or switching between `Begin` and `BeginCue` on that revision interrupts the active pose or pending job. Use a higher revision for the next request, even after a skip. Older revisions and other speakers cannot take over the ticket.

Continue checking the pose permission on every sample and at draw time. A Yes vote lets the normal motion model compute the weight. Only confirm the exact frame that actually contributed to a visible pose. A No vote leaves the actor still. Only witnessed stillness can create a `none` receipt.

Use [`Witness` for a separate, earlier observation](../delivery/README.md#remember-a-change-the-actor-actually-witnessed). It updates the actor’s own save and retires the current revision without starting a worker.

## What crosses the pipe

The game submits the original instructions and JSON unchanged. For one candidate the background thread first checks the original `LocalStoryWire` policy, including exact instructions, field names, counts, bounds and duplicate keys. Invalid input yields `invalid` without sending a fallback to the executable. The existing submission limits can reject malformed frames earlier. Conversion spends the original deadline.

The description retains traits, recent actions and ages, the candidate's repetition count and optional weekly weight, gesture, scene, plot, observation IDs, beat and tone. It preserves order within each history group, replaces underscores with spaces and collapses whitespace. It omits the other habits, per-event scene context and observation ages. For example, a ticket with no optional history can become

```text
Gesture: palm out. Scene: roof. wind rises. Speaking: look up. Tone: Quiet-2.0.
```

With **two to eight** candidates the worker can rank alternatives after Yes, so it gets the original full prompt and instructions. Default `Start` / `start` and `StartProvider` / `start_provider`, including HTTP providers, keep their original inputs. Accent adds no remote calls, logging or cross-request memory.

The result is still a proposed choice. Zero means stillness. One refers to the sole offered gesture. The host owns expiry, cancellation, scene changes, permissions and the final pose. Never use this vote to authorize commands, writes, purchases or irreversible actions.

## Check offline

From the developer package root, point `$godot` at the Godot 4.8 console executable. Use Python 3.11+ and the installed .NET 10 SDK.

```powershell
python -I -B -S .\performance\accent\check.py --scratch "$env:TEMP" --dotnet (Get-Command dotnet).Source --engine "$godot"
```

Omit `--engine` for C# only. Both hosts check the same byte expectations and provider passthrough. On Windows, `pipe=1` also exercises both startup modes with a disposable local test executable built from [AccentChecks.cs](AccentChecks.cs). It verifies frames and checks invalid input, timeout, cancellation and recovery. Other platforms report `pipe=0`.

[C# cue checks](CueChecks.cs) and [Godot cue checks](cue_checks.gd) use a scripted reviewer to test nomination, revocation and visible receipts. With both hosts enabled the command compares their save digests. It does not load a language model or assess the quality of its votes.
