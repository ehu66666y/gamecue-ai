# What can the companion see?

GameCue AI 0.8.0 · LSM · [中文](PERCEPTION.zh-CN.md) · [Runnable tests](../tests/perception/README.md)

A cupboard rattles behind a wall. Mei can listen again. She can name a cupboard once she gets a clear view. If she turns away, the last direction fades. Even a perfect memory cannot put the cupboard back on the list of targets.

Use one `Perception` per actor on the game thread. Supply **two inputs** for the same simulation step. The first is what this actor sensed. The second is an independent live list of observable objects the actor can currently interact with. Remove missing, disabled, blocked and forbidden items upstream. A candidate must appear in both inputs with the same generation, public description, capabilities and spatial data. Passing a whole scene as the live list defeats this check.

## Build one public item

The cupboard below is a simple learning example. Its three scripted samples say nothing about complex sensor data or a physical machine.

| Field | Accepted values |
| --- | --- |
| `actor`, `id`, each entry in `tags` and `verbs` | 1–64 ASCII characters from `[A-Za-z0-9_.-]`. Each live ID occurs once. An item has 0–32 tags and 1–32 verbs. |
| `label`, `names` | A public label up to 128 UTF-16 units and up to 16 public aliases of 64 units each. Put Chinese names here. Register “打开” as an action phrase for `open`. |
| `generation`, `distance`, `alignment` | Positive integer instance generation, finite nonnegative distance and finite alignment from −1 to 1. In Godot supply all three arrays, including empty `tags` or `names`. |

For attributes, translate only this turn's public tags. The [terminal example](COORDINATION.md) maps `hue.amber` to one synonym group `["amber", "琥珀色"]`. Putting “琥珀色” in `tags` can cause `invalid_live` in Godot or an exception when constructing a C# `ObservedItem`.

## C# and Unity

```csharp
using LSM.GameAI;

static class Example
{
    public static void Main()
    {
        var senses = new Perception("mei", epoch: 1, memoryTicks: 4, capacity: 2);
        var cabinet = new ObservedItem("cabinet", 1, "Cupboard",
            new[] { "open" }, new[] { "furniture" }, new[] { "cabinet", "柜子" }, distance: 3, alignment: 1);

        var heard = senses.Sample("mei", 1, 0, 10, 0,
            new[] { Percept.Sound("unknown", 40) }, System.Array.Empty<ObservedItem>());
        var seen = senses.Sample("mei", 1, 0, 11, 1,
            new[] { Percept.Sight(cabinet, 90, "front") }, new[] { cabinet });
        if (!seen.Valid || !senses.IsCurrent(seen, "mei", 1, 0, 11, 1))
        {
            System.Console.Error.WriteLine(seen.Valid ? "stale" : seen.Reason);
            return;
        }
        var lost = senses.Sample("mei", 1, 0, 12, 2,
            System.Array.Empty<Percept>(), System.Array.Empty<ObservedItem>());
        // heard.Next == "listen", seen.Next == "preview", lost.Next == "reobserve".
        // Only seen.Items contains the cupboard. lost.Confidence is 68.
        System.Console.WriteLine(heard.Next + " " + seen.Next + " " + lost.Next + " " + lost.Confidence);
    }
}
```

In Unity, attach **GameCue AI / Perception Sensor** at eye height with +Z forward. Configure blocker layers, excluding the actor and interaction points. After physics sync, call `sensor.Scan(senses, actor, epoch, revision, tick, sequence, permitted, targets, soundPositions, proximityPositions)`. Pair each permitted descriptor with its current `Transform`. Increase its generation on replacement or reuse. A disabled renderer on the target itself excludes it. The host filters child renderers, stealth rules and game-specific prohibitions. Only supply positions of actual pulses.

For the existing room, set `companion.CanPerceive = sensor.CanSee` before `Prepare()` to gate visibility. Compose it with your permission checks. To integrate the complete belief state, build `TurnContext` from `frame.Items` and filter distance maps, horizontal coordinates and offer IDs to those same items. In plain C#, `PerceptionCone` accepts actor-local forward, right and optional up offsets plus the game's occlusion result.

## Godot 4

```gdscript
extends RefCounted
const P := preload("res://addons/gamecue_ai/perception.gd")
var senses := P.new("mei", 1, 4, 2)

func observe_cupboard() -> Dictionary:
    var cabinet := {"id": "cabinet", "generation": 1, "label": "Cupboard", "verbs": ["open"],
        "tags": ["furniture"], "names": ["cabinet", "柜子"], "distance": 3, "alignment": 1}
    var heard := senses.sample("mei", 1, 0, 10, 0, [P.sound("unknown", 40)], [])
    var seen := senses.sample("mei", 1, 0, 11, 1, [P.sight(cabinet, 90, "front")], [cabinet])
    if not seen.valid or not senses.is_current(seen, "mei", 1, 0, 11, 1):
        push_warning("stale" if seen.valid else seen.reason)
        return {}
    var lost := senses.sample("mei", 1, 0, 12, 2, [], [])
    return {"heard": heard.next, "seen": seen.next, "now": lost.next}
```

For a live room, attach `perception_sensor_2d.gd` to a Node2D at the eye. Rotate its local +X toward the view. In a physics step call `sensor.scan(senses, actor, epoch, revision, tick, sequence, permitted_points, sound_positions, proximity_positions)`. Supply authorized `smart_object.gd` points and arrays of global Vector2 pulse positions. Set `occluders` to the blocker layers. A zero mask explicitly disables the sensor's ray. Use `see(item, position, allowed)`, `hear(position)` and `nearby(position)` for a custom scene.

`smart_object.gd` assigns a new `generation` on **every** `_enter_tree()`, including when a pooled node returns. Read it after the point enters the tree. A value assigned before entry gets overwritten. Rebuild cached rows and compare the current generation in both guards. If you replace the occupant without re-entering the tree, the host must change its identity.

Pass only `frame.items` as the visible list for `interaction.gd`'s `observe`. Derive Grounded targets and actions from the same IDs. Exclude hidden aliases, distances and nodes. Keep the offer revision with its ticket.

### Reusing static observations in Godot

For a fixed viewpoint, `P.Catalog` can validate and copy a public row once. This example assumes a stationary shelf. Compute `clear_view` from the fresh sight test and `live_permission` independently from the current generation, reach, permissions and line of sight. Pass both each time.

```gdscript
extends RefCounted
const P := preload("res://addons/gamecue_ai/perception.gd")
var senses := P.new("mei", 1)
var room := P.Catalog.new(32)
var shelf := room.prepare({"id": "shelf", "generation": 1, "label": "Shelf",
    "verbs": ["inspect"], "tags": ["furniture"], "names": [], "distance": 3, "alignment": 1})

func scan(tick: int, seq: int, revision: int, clear_view: bool, live_permission: bool) -> Dictionary:
    var live := []
    var evidence := []
    if not shelf.is_empty():
        if live_permission:
            live.append(shelf)
        if clear_view:
            evidence.append(P.sight(shelf, 90, "front", room))
    return senses.sample("mei", 1, revision, tick, seq, evidence, live, room)
```

- Reuse only the exact returned snapshot with the same catalog. A raw row, copy, foreign snapshot or replaced row still goes through normal validation. `prepare` copies and freezes the public arrays. It returns an empty dictionary on invalid input or when a new ID would exceed capacity (default 1,024). Stop using the old row on failure.
- Rebuild when **any** public field changes, including generation, distance or alignment. Use raw rows when the actor or target moves frequently. Never share viewpoint-dependent measurements between different views. The optional argument leaves existing sensor calls unchanged.
- `room.forget(shelf)` releases that registration. Use `room.clear()` when unloading. Neither call revokes permission. Drop the item from the live list immediately, advance the revision on permission changes and recompute before confirmation. Supplying the same stale snapshot on both sides defeats freshness checks.

Prepare only the active room during loading. In the [Godot comparison](../benchmarks/senses08/catalog/README.md), registering all 65,536 stationary rows at once took 782 ms.

## Reading a frame

The easiest path from perception to a command is [ReviewCoordinator](COORDINATION.md), even with review disabled. Pass the **original** frame to `ask`, then fresh original frames to `confirm` and `settle`. A dictionary copy or `for_signal` result loses frame identity. For [LiveCommands](COMMANDS.md), first check `valid` and `is_current` against the host's current stamp, then pass exactly `{actor, revision, items}` plus a separate `frame.tick`. In C# use `new TurnContext(frame.Actor, frame.Revision, frame.Items)` and `frame.Tick`.

If a refresh fails, disable confirmation and show the reason. For `invalid_live`, check duplicate IDs, field types and tag spelling. For `stale`, check clock rollback and repeated sequence numbers. A rejected old batch can leave an earlier snapshot current. Never fall back to it. On withdrawal call `invalidate()` / `Invalidate()` immediately, even if sampling failed. Stop host movement independently of any pending review.

| Next | UI response | Eligible items |
| --- | --- | --- |
| `preview` | Offer the visible target if the request and verb match | One |
| `ask` | Clarify between visible options or resolve a conflict | Multiple, or none on conflict |
| `listen` | Listen for another pulse | None |
| `reobserve` | Look again in the suggested sector | None |
| `abstain` | Wait for evidence or fix an invalid batch | None |

For a question about a sound or vibration, use `frame.ForSignal()` or `P.for_signal(frame)`. It returns anonymous advice even when an unrelated item is visible. The normal visual frame favors current sight. Cues contain only kind, sector and strength. Strength is a game heuristic on 1–100. Below 70, sight is a glimpse. Below 35, direction becomes unknown. The strongest anonymous pulse wins, with input order breaking ties. Distinct known sectors within 12 points of the peak call for clarification. Repetition never amplifies a pulse.

Both sensors use a full cone angle in degrees. Sight strength is 100 minus the floor of 40 times distance divided by sight range. Sound and proximity fall linearly to zero at their respective ranges. A blocker halves those signals and removes their direction. Zero range disables a channel. Only current clear sight matched to the live list enters memory. Confidence fades linearly, rounded up, until expiry. A new sight refreshes a slot. The oldest slot is evicted first.

## Lifetime and limits

- Stamp a batch when sensed. Never retag delayed events. Start a positive save epoch and nonnegative revision, tick and sequence. Every batch needs a greater sequence, even in the same tick. Old or foreign batches return invalid. A malformed new batch consumes its sequence and invalidates the previous frame.
- Advance revision to forget a room or permission context. Use a greater epoch on load with `Reset` / `reset` and reset the interaction ledger and open offers too. Defaults retain 8 traces for 12 ticks. Choose 0–32 slots and 1–3,600 ticks. A batch allows 128 distinct live items, 128 sight events and 32 anonymous cues. Weak sightings count as cues.
- Reject invalid frames. `IsCurrent` / `is_current` compares the original snapshot and stamp. Recompute the inputs at confirmation and settlement and require the same actor, epoch, revision, ID, generation and permitted verb. Preserve cancellation and explicit player confirmation. A frame grants no execution rights.
