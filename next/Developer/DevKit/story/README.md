# When should the teacher raise a finger?

[简体中文](README.zh-CN.md)

The class has seen the proof. A pupil still looks puzzled. The teacher often raises an index finger to underline the key point. A quiet greeting in the next room might need no gesture at all.

`StoryAdvisor` asks for **one optional cosmetic cue**. You supply the story facts, a short list of authored gestures and the actor's tendencies. Your game owns the final decision, animation, interruption and save. One instance belongs to one world, save and actor on the game thread. It does no I/O, inference, movement or gameplay writes.

## Try a single turn

These examples replay a fixed reply so you can exercise the lifecycle without a model. A real reply can arrive several frames later. The host calls the receipt function only when it knows whether the animation was actually visible.

### C# 8 and Unity

```csharp
using LSM.GameAI;

public sealed class TeacherCue
{
    readonly StoryAdvisor teacher = new StoryAdvisor("school", "slot3", "tutor",
        new[] { "index_raise", "small_nod" },
        traits: new[] { "emphasizes_with_index" });

    public StoryAdvisor.Ticket PrepareLesson()
    {
        teacher.Update(100, "classroom", "proof_ready", "explain_key_point", "firm",
            speaking: false, preparing: true);
        teacher.Observe(100, "pupil_confused");
        return teacher.Request(1100);
    }

    public string EnterLine(StoryAdvisor.Ticket turn)
    {
        teacher.Update(1500, "classroom", "proof_ready", "explain_key_point", "firm");
        return teacher.Resolve(turn, 1500, "{\"choice\":1}", hostAllows: true);
    }

    public bool Receipt(StoryAdvisor.Ticket turn, long nowMs, bool visible) =>
        teacher.Report(turn, nowMs, visible);
}
```

### Godot 4.8

```gdscript
extends RefCounted
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var teacher := Advisor.new("school", "slot3", "tutor",
    ["index_raise", "small_nod"], false, ["emphasizes_with_index"])

func prepare_lesson() -> Advisor.Ticket:
    teacher.update(100, "classroom", "proof_ready", "explain_key_point", "firm", false, false, true)
    teacher.observe(100, "pupil_confused")
    return teacher.request(1100)

func enter_line(turn: Advisor.Ticket) -> String:
    teacher.update(1500, "classroom", "proof_ready", "explain_key_point", "firm")
    return teacher.resolve(turn, 1500, '{"choice":1}', true)

func receipt(turn: Advisor.Ticket, now_ms: int, visible: bool) -> bool:
    return teacher.report(turn, now_ms, visible)
```

Use your own catalog IDs. Give each ID a fixed map to a cosmetic animation, blend channel or `GesturePlayer`. Keep pose parameters, sequence numbers, repetition counts and gameplay calls entirely in the host. An empty result is final for that ticket. If your cutscene or rig vetoes a gesture, pass `false` to `Resolve` even for a valid reply.

## Connect a background worker

1. Call `Update(nowMs, scene, plot, beat, tone, speaking, paused, preparing)` when the game state changes and before consuming a result. Use monotonic milliseconds. Keep the same scene, plot, beat and tone for the transition from preparation to speech. Give adjacent lines different beat markers. A silent frame can still record observations. A paused frame cannot.
2. Call `Observe` once per authored event that this actor perceived. Do this before `Request`. New evidence invalidates an unanswered request. An already accepted gesture can still receive its visibility report.
3. `Request(nowMs, ttlMs)` returns a ticket or null. The default lifetime is 3500 ms, valid from 1 to 15000 ms. At the deadline the reply is already too late. On the game thread, retain the **original object** alongside its worker job. Generation numbers and display fields grant no permission.
4. With a ready `StoryWorker`, submit `worker.Submit(StoryAdvisor.Instructions, turn.Prompt, turn.Choices.Length, 3500)`. For Godot use `worker.submit(Advisor.INSTRUCTIONS, turn.prompt, turn.choices.size(), 3500)`. Send only those arguments to inference. Never send the save, actor handle, transcripts or player data. If submission returns 0 or the job fails, consume the ticket with `Resolve(turn, nowMs, "", false)`. Continue dialogue independently.
5. Poll on subsequent frames. Pair the matching job ID and worker instance with its original actor and ticket. Drop a reply when `Pending(turn, nowMs)` is false. If a reply arrives early, keep it locally until the speaker actually enters the line. Resolve exactly once with the raw wire and the current host permission. Calling during preparation consumes the ticket with no gesture.
6. `Report(turn, nowMs, true)` once the animation visibly contributes. Use `false` for a failed start or a stop before it became visible. A positive return means the receipt was consumed. There is a separate 2000 ms receipt window after resolution. A missing receipt, invalid reply, veto, cancellation or failed start adds no habit. A valid approved zero records a deliberate abstention.
7. On interruption call `Interrupt()`, stop the host animation and cancel the matching worker job if it is still running. A change of scene, plot, beat, tone, a pause or the end of speech also revokes work. Start with a fresh frame after interruption. Always discard old job mappings on reload.

## Wire and limits

Use authored ASCII markers made of letters, digits, `_`, `.` and `-`. Scope IDs take 1–64 characters. Story markers, traits and gesture IDs take 1–32. Supply 1–8 distinct gestures and up to eight distinct traits. `none` is reserved as a gesture ID. C# rejects bad construction with an exception. A misconfigured Godot instance remains disabled and exports an empty string.

`Prompt` is compact JSON version 1, bounded to 4096 bytes. It carries `traits`, eligible `choices`, `recent`, `habits` and the current `scene`, `plot`, `beat` and `tone`. Use a distinct plot marker whenever story progress changes. This reply selects the first eligible gesture.

```json
{"choice":1}
```

Only `{"choice":0}` or one 1-based digit in the ticket's choices is valid. The grammar permits only JSON whitespace around tokens, up to 64 bytes total. Extra keys, pose data, verbs, prose, duplicate keys, strings and floating-point numbers consume the request without a cue. Always map the returned ID. Cooldowns can change indices between tickets.

Each actor has one pending request or one outstanding receipt. Requests are at least 500 ms apart. Decisions, including an approved zero, have an 1800 ms minimum gap. For 18 seconds the same scene/plot/beat and each played gesture are suppressed. Constructor `allowRepeat: true` opts into shorter repeats while retaining the two minimum gaps.

## Inspect, save and reload

Call `MemorySummary()` for the same six newest events and per-gesture totals the model sees. `count` counts played gestures or abstentions. Each event contributes `floor(3600000000 / (3600000 + ageMs))` to `weight`, starting at 1000 and falling to 500 after one hour. Entries expire after seven days of supplied time. At most 16 observations and 16 decisions survive. Observation spam cannot evict a gesture cooldown.

Scene changes retain memory. Refresh `Update` with the save clock, then place `ExportMemory()` in the corresponding actor's save record. The format is ASCII, at most 8192 bytes, LF separated, oldest first, no trailing newline.

```text
GCM1|school|slot3|tutor
observed|1500|classroom|proof_ready|explain_key_point|firm|pupil_confused
played|0|classroom|proof_ready|explain_key_point|firm|index_raise
```

Rows contain kind, age in milliseconds, scene, plot, beat, tone and marker. A `none` row uses ID `none`. Store these bytes unchanged using your game's save-integrity mechanism. The snapshot contains scope IDs and never belongs in the model prompt.

On reload call `ImportMemory(snapshot, nowMs)` before providing the new frame. Ages rebase onto the new clock. Time offline does not age them. Import revokes live work even for an identical snapshot. Wrong scope, version, malformed rows or missing gesture IDs reject the whole snapshot. The previous memory remains inspectable but advice is disabled until a valid import or explicit `ClearMemory(nowMs)`. Clock rollback has the same effect. Use a new instance for a different world, save or actor.

## Offline verification

Run `python check.py` from this folder with one or more of `--engine <Godot console executable>`, `--editor <Unity Editor directory or Unity.exe>` and `--dotnet <dotnet executable>`. The test targets Godot 4.8, Unity 2022.3 Roslyn/Mono and .NET SDK 10 with a C# 8 .NET Standard 2.1 library. It replays the same calls, checks independent expected results and compares traces. It never starts the Unity editor or a language model. Use `--scratch <directory>` for temporary files and `--out <new file>` for the JSON report.
