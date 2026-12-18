# Should the speaker make this gesture now?

[简体中文](README.zh-CN.md)

Use this optional helper when one character can nod, lift a finger or show another authored habit. The game owns the allowed poses and their meaning. A background story model sees plot, tone, recent events and any matching weekly history. It can decline every proposal. On acceptance, the small local GesturePlayer model shapes the timing and strength of an additive pose.

Copy `runtime/GestureDirection.cs` into `CSharp/Runtime` in the same assembly as LocalStoryWire, or `runtime/gesture_direction.gd` into `Godot/addons/gamecue_reader`. The kit supplies GestureRecollection, StoryAdvisor, LocalStoryWire, StoryWorker, GesturePlayer and GestureWeights. Existing integrations can remain unchanged. Supply the game's own pose clips and map gesture IDs to those clips.

## Choose how much to delegate

* Pass no scores to let the story model choose among all currently eligible IDs, including the option of stillness. The helper uses ordinal ASCII order for choices, habit entries and matching weekly keys. It preserves recent event order and keeps the reserved stillness entry in its original position.
* Supply integer scores from 0 through 1000 to propose only the highest positive eligible ID. The model sees one option and can say yes or no. Equal scores use the ordinally first ID. Omitted IDs and zeros are excluded. Unknown IDs, invalid scores or no eligible positive score suppress the request. A declined proposal ends the attempt.

Use game information such as an occupied hand or the stress of a spoken syllable to score poses. A learned local scorer can supply the same map. The included GesturePlayer predicts the movement curve. It does not learn an ID ranking from the game's animation clips. Scores, raw dialogue, actor and save identity stay out of the prompt. Only the original story instructions and permitted v1 fields cross the worker boundary. The helper translates the answer back to the original ticket index before resolution.

## C# 8 and Unity

```csharp
using System.Collections.Generic;
using LSM.GameAI;

public sealed class Tutor
{
    public readonly GestureDirection Cues = new GestureDirection(
        "school", "slot3", "tutor", new[] { "small_nod", "index_raise" },
        new[] { "explain/firm", "greet/warm" });

    public StoryAdvisor.Ticket Prepare(StoryWorker readyWorker, long now,
        GestureDirection.Frame frame, bool handFree, int stress)
    {
        var scores = new Dictionary<string, int> {
            ["index_raise"] = handFree ? stress : 0, ["small_nod"] = 500
        };
        return Cues.Begin(readyWorker, now, frame, scores);
    }

    public float Sample(StoryAdvisor.Ticket line, long now, GestureDirection.Frame frame) =>
        Cues.Tick(line, now, frame, .8f, .4f, .1f, .6f, .7f);

    public bool OnVisible(StoryAdvisor.Ticket line, long now, GestureDirection.Frame frame) =>
        Cues.ConfirmVisible(line, now, frame);
}
```

## Godot 4

```gdscript
extends RefCounted

const Direction := preload("res://addons/gamecue_reader/gesture_direction.gd")
var cues := Direction.new("school", "slot3", "tutor", ["small_nod", "index_raise"],
    ["explain/firm", "greet/warm"])


func prepare(ready_worker, now: int, frame, hand_free: bool, stress: int):
    var scores := {"index_raise":stress if hand_free else 0, "small_nod":500}
    return cues.begin(ready_worker, now, frame, scores)


func sample_pose(line, now: int, frame) -> float:
    return cues.tick(line, now, frame, 0.8, 0.4, 0.1, 0.6, 0.7)


func on_visible(line, now: int, frame) -> bool:
    return cues.confirm_visible(line, now, frame)
```

## Run one line

1. Create one instance per world, save and actor. Start a trusted StoryWorker or connect an existing LocalStory provider. On the game thread, wait for readiness across frames. Begin replaces the actor's previous line and submits once. A null ticket means skip. Other actors can borrow the same worker when ready. Let this helper alone poll and cancel its job. Call Interrupt before closing the worker on exit.
2. Build a fresh frame using `new GestureDirection.Frame(speaker, scene, plot, beat, tone, revision, allowed, speaking)` or `Direction.Frame.new(...)`. Keep the nonnegative revision stable for a line. Change it when the line, rig or pose availability changes. Include pause, current speaker ownership and the game's cosmetic permission in allowed. Use false for speaking during preparation. Optional Begin arguments after scores are the lifetime in milliseconds (1–15000, default 3500) and a single observed marker.
3. Keep the exact ticket for callbacks. Tick every frame with a monotonic clock in milliseconds and fresh permission, including during preview. An early reply waits for speech. A changed frame, lost permission, ended speech or expiration discards pending work. End(line) cancels only that line. Interrupt cancels the actor's current work. Never submit the ticket's display fields separately.
4. Tick takes emphasis, pace, fatigue, familiarity and energy in [0,1], then optional repeats (1–3) and witnessedStill. Replace the additive weight every frame, including zero. Select the pose by the current Gesture ID and clear its previous layer when the ID changes. Use ConfirmVisible only when the sampled pose actually contributed on screen, with that same ticket, timestamp and frame. Starting the player or sampling a positive weight alone never writes a played receipt. The first visible receipt must arrive before the line expires and within 2000 game milliseconds of acceptance. A confirmed pose can finish after the decision deadline.
5. A valid zero decision enters recent history. Set witnessedStill only for game-confirmed stillness on the speaking frame to also count it in weekly history. Timeouts and vetoes do not count. The helper retains the original advisor cooldowns.
6. Save ExportMemory and ExportTrends together after the current tick. AdvanceIdle(now) advances an idle actor before saving. ImportMemory(memory, trends, now) uses the existing GCM1 and GCR1 formats. Keep the exact catalog and moment order used by that save. Import cancels active work. A rejected import or clock rollback requires a valid reload or ClearMemory. The Godot equivalents use snake_case.

## Check gesture direction

Run from the built or extracted developer folder containing `direction` and `DevKit`. This PowerShell example uses Python 3.11+ and the .NET 10 SDK with synthetic replies. The game itself needs no Python.

```powershell
python -X utf8 -I -B -S direction/check.py --kit DevKit --scratch $env:TEMP --dotnet (Get-Command dotnet).Source
```

To include Godot 4.8 and Unity 2022.3, add `--engine $godot --editor $unityEditor` with the paths to the console executable and `Unity.exe`. For a CPU comparison, add `--worker $gameCueStory --out $freshJson` with the original `GameCueStory` folder from the matching full Windows x64 player and a new report path. The check verifies the executable, manifest and assets and uses a local pipe.

## What the checks showed

Godot 4.8, .NET SDK 10.0.303 and Unity 2022.3.62f2c1 Roslyn/Mono passed 119 cases per host and a two-actor worker test. They agreed on projected prompts, choices and both save streams. A custom provider returning the literal word timeout produces the status late in Godot and invalid in C#. Both discard it. The checks included actual cancellation and wall-clock expiry. No Unity editor scene, standalone game or rig was rendered.

One Qwen2.5-0.5B-Instruct Q4_K_M CPU process received each public parcel example once per catalog order and mode. These are development checks with 12 cases per order. Median elapsed time covers 24 local pipe round trips per row.

| Mode | Original matches | Reversed matches | Changed decisions | Median ms |
| --- | ---: | ---: | ---: | ---: |
| Unmodified advisor | 6 | 8 | 5 | 159.93 |
| Canonical order | 6 | 6 | 0 | 207.28 |
| One host proposal | 9 | 9 | 0 | 147.04 |

The last row uses an illustrative host rule. Accented tones assign 800 stress and other tones 250. The two pose centers are 800 for lifting a finger and 250 for nodding. The host scores proximity. The model still declined the first clue and reminder, and raised the finger again on the repeated line. These numbers do not estimate quality on new scenes or guarantee a speedup.

In 16 separate synthetic comparisons the recent history was empty. The two-gesture character stayed still in all eight trials. In the kit's two single-gesture shop examples the model raised a finger with empty history and declined after 24 lifts in the preceding week. With 24 still receipts it declined only during explanation. With 12 lifts and 12 still receipts it declined only on a new clue. This shows a response to memory in those examples. No live player history was used.
