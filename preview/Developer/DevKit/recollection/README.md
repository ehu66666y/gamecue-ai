# What did the teacher do in earlier lessons?

[简体中文](README.zh-CN.md)

`GestureRecollection` adds an optional history of visible gestures and witnessed stillness to a `StoryAdvisor` ticket. A teacher who raised a finger in previous explanations may choose a different response today. The language model sees the pattern alongside today's plot and tone. The game retains every permission, pose, cooldown and interruption.

## Copy into a game

Copy `runtime/GestureRecollection.cs` beside `StoryAdvisor.cs` in `CSharp/Runtime`, or `runtime/gesture_recollection.gd` beside `story_advisor.gd` in `Godot/addons/gamecue_reader`. The examples below also use the corresponding `StoryWorker` file. A developer can send the same instructions, prompt and choice count to their own background model.

Use one wrapper per world, save and actor on the host thread. It owns its advisor. Register up to eight distinct `beat/tone` pairs. Each part is a 1–32 character authored ASCII marker made from letters, digits, `_`, `-` and `.`. Pairs intentionally span scenes and plots. Choose separate beat IDs if their meanings differ. Passing an empty list disables retention and preserves the original prompt byte for byte. Existing games can also keep using `StoryAdvisor` alone.

### C# 8 and Unity

```csharp
using LSM.GameAI;

public sealed class LessonCue
{
    public readonly GestureRecollection Actor = new GestureRecollection(
        "school", "slot3", "tutor", new[] { "index_raise", "small_nod" },
        new[] { "explain/firm", "greet/warm" });

    public int Queue(StoryWorker worker, StoryAdvisor.Ticket turn, long now)
    {
        string prompt = Actor.Prompt(turn, now);
        if (prompt.Length == 0) return 0;
        int job = worker.Submit(StoryAdvisor.Instructions, prompt, turn.Choices.Length, 3500);
        if (job == 0) Actor.Resolve(turn, now, "", false);
        return job;
    }

    public string Receive(StoryAdvisor.Ticket turn, int job, StoryWorker.Reply reply,
        long now, bool allowed, bool witnessedStill)
    {
        if (job <= 0 || reply == null || reply.Job != job || !Actor.Pending(turn, now)) return "";
        return Actor.Resolve(turn, now, reply.Wire, allowed && reply.Error == "", witnessedStill);
    }
}
```

### Godot 4.8

```gdscript
extends RefCounted

const Actor := preload("res://addons/gamecue_reader/gesture_recollection.gd")
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
var actor := Actor.new("school", "slot3", "tutor", ["index_raise", "small_nod"],
    ["explain/firm", "greet/warm"])


func queue(worker: Worker, turn, now: int) -> int:
    var prompt := actor.prompt(turn, now)
    if prompt.is_empty():
        return 0
    var job := worker.submit(Actor.Advisor.INSTRUCTIONS, prompt, turn.choices.size(), 3500)
    if job == 0:
        actor.resolve(turn, now, "", false)
    return job


func receive(turn, job: int, reply: Worker.Reply, now: int, allowed: bool, witnessed_still: bool) -> String:
    if job <= 0 or reply == null or reply.job != job or not actor.pending(turn, now):
        return ""
    return actor.resolve(turn, now, reply.wire, allowed and reply.error == "", witnessed_still)
```

## One turn

1. Use monotonic milliseconds. Call `Actor.Update(now, "classroom", "proof_ready", "explain", "firm")` or `actor.update(...)` on the current frame. Refresh on every change and before resolving or reporting. Call `Observe` for any authored evidence before requesting.
2. When the worker is ready, get `turn = Actor.Request(now)`. Skip null tickets. Queue once and retain the worker instance, positive job ID, actor and original ticket together. Poll on later frames. Keep early replies locally until speech begins. Feed only the matching reply to `Receive`.
3. Set `witnessedStill` only when the host actually observed a deliberate still beat on this speaking frame. The long history requires current permission and the exact worker reply `{"choice":0}`. The short advisor can also accept whitespace around JSON tokens. A missing or vetoed reply never counts as stillness.
4. A returned ID can select a host-authored cosmetic. For an accepted gesture call `Actor.Report(turn, now, visible)` or `actor.report(turn, now, visible)` once within 2000 ms. Only a confirmed visible contribution counts. A successful `GesturePlayer.TryStart` alone cannot establish visibility. Empty IDs trigger no motion.
5. On interruption revoke the actor ticket, cancel its worker job, forget the mapping and stop the host pose. Close the worker during teardown. Never send a snapshot, script, transcript or player data to inference.

## Retention and save integrity

One byte counts each outcome per registered pair per week, saturating at 255. At most 576 counters survive. The current week has weight 8 and each earlier week loses one point per count. A receipt disappears at the eighth weekly boundary, after 49–56 days of supplied time. Recent receipts can also be present in the original seven-day memory. The weights describe tendencies and overlap with the short history.

`Prompt(turn, now)` returns an empty string for an invalid ticket. For a live matching ticket it can add a single JSON member such as `"weeks_same_beat_tone_weight":{"none":7,"index_raise":21,"small_nod":0}`. Only stillness and eligible gestures appear. The original prompt is kept if no score survives or the addition would exceed 4096 ASCII bytes. Instructions and the reply grammar stay unchanged.

Save `ExportMemory()` and `ExportTrends()` together in the same protected actor record. Restore with `ImportMemory(memory, trends, now)` before a fresh frame. Godot uses `export_memory`, `export_trends` and `import_memory`. The weekly phase rebases to the new clock. Time offline does not count. For a one-time upgrade of a short-only save, use the newly created wrapper's empty `ExportTrends()` as the second input.

The extra snapshot is at most 4096 ASCII bytes, LF separated. Its `GCR1` header binds the world, save, actor, ordered catalog and ordered pairs. The phase in milliseconds precedes sorted nonempty rows. Row key `ageInWeeks × pairCount + pairIndex` is followed by counts for stillness and then each catalog item. No scene logs or free text survive here. Malformed or mismatched imports revoke work and leave the previous pair inspectable. A valid import or `ClearMemory(now)` is required after rejection or clock rollback. Protect both blobs with your own save integrity checks. A syntactically valid replacement can alter scores.

## Offline checks and local CPU observations

From this directory, use Python 3.11+ and one or more installed hosts. Set the variables to the Godot console, Unity executable, scratch directory and an unused output file. Add `--kit <root>` to check a copied kit. Add `--worker <GameCueStory>` only for a trusted local Windows x64 build. The verifier pins the tested binary hash by default. For your own trusted build, pass its `--expected-sha256`.

```powershell
python -B check.py --engine $godot --editor $unityExe --dotnet (Get-Command dotnet).Source --scratch $scratch --out $freshJson
```

[Recorded results](results.json) cover a copied kit on Windows, Godot 4.8, Unity 2022.3.62f2c1 Roslyn/Mono and .NET SDK 10 with a C# 8 .NET Standard 2.1 library. Each host matched all 46,001 operations including a 12-week session with 12,000 synthetic receipts, clock and cancellation failures, 42 malformed save pairs and saturated histories. The largest tested prompt was 3150 bytes and the trend snapshot reached 3311 bytes. No Unity GUI, player build or rig was exercised.

One local Qwen2.5-0.5B-Instruct Q4_K_M CPU worker received the verified synthetic prompts via the native pipe. Each group had identical base JSON at day eight. Only the optional field varied after 24 simulated receipts in the first eight minutes. The short history was empty. Choice 0 means stillness, 1 means index raise and 2 means nod. A dash marks an untested combination.

| Development scene | No field | 24 still | 24 index | 24 nod | 12 still + 12 index |
| --- | ---: | ---: | ---: | ---: | ---: |
| proof / arrival / doubt | 0 | 0 | 0 | 0 | – |
| shop_explain | 1 | 0 | 0 | – | 1 |
| shop_clue | 1 | 1 | 0 | – | 0 |

All twelve initial two-choice probes returned zero. The two additional shop scenes use the stage development controls with one gesture and an expressive trait. Both switched from 1 to 0 after repeated index raises. Still and mixed histories produced different responses across the two beats. These are twenty development probes from one small model. They show sensitivity to history in some contexts and give no estimate of artistic quality or general accuracy.
