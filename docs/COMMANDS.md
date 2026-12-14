# Connect one action in your own game

GameCue AI 0.8.0 · LSM · [简体中文](COMMANDS.zh-CN.md)

In this **simple teaching example**, a player asks a guide to log a redwood. The player confirms the preview. The host records the observation on arrival. A Boolean stands in for the journal. The example teaches short local English and Chinese commands. It cannot predict performance on complex data or a physical machine.

The game supplies action phrases, current public objects and the rules for applying an effect. Adding an instance, renaming it or changing rooms needs no retraining. Navigation, animation, saving and perception belong to the game.

## Install and see a preview

- In Godot 4.8, copy the add-on so its path is `res://addons/gamecue_ai/`. Attach the following script to a Node in an empty scene. Running it prints `preview observe tree_27` and leaves the journal empty.
- In Unity 2022.3, install the local Unity tarball with Package Manager. Save the C# sample as `FieldNotes.cs`. A standalone .NET host can reference the .NET Standard 2.1 GameCue AI SDK instead.

## Godot

Show Confirm only when `offer.can_confirm` is true. Capture the displayed `offer.token` on button down. Pass that token and the current simulation tick to `on_confirm` on release. Only start navigation if it returns true. Pass the same token to `on_arrival` at the destination. Give Stop a separate button wired to `on_stop`.

```gdscript
extends Node

const Commands := preload("res://addons/gamecue_ai/live_commands.gd")
var stream := Commands.new()
var logged := false
var revision := 1


func _ready() -> void:
	if not stream.configure({"observe": ["observe", "log", "记录"]}, [], 300, null, true):
		push_error("Invalid vocabulary")
		return
	var offer := on_text("Log the redwood", 0)
	print(offer.route, " ", offer.verb, " ", offer.target)
	# Connect confirmation to a separate button, not to on_text.


func view() -> Dictionary:
	var items := []
	if not logged:
		items.append({"id": "tree_27", "generation": 1, "label": "Redwood",
			"names": ["redwood", "红杉"], "verbs": ["observe"], "tags": [],
			"distance": 2.0, "alignment": 0.99})
	return {"actor": "guide", "revision": revision, "items": items}


func on_text(line: String, tick: int) -> Dictionary:
	return stream.ask(line, view(), tick)


func on_stop() -> void:
	stream.invalidate()


func allowed(command: Dictionary) -> String:
	if logged or command.target != "tree_27" or command.generation != 1 or command.verb != "observe":
		return "unavailable"
	return ""


func on_confirm(displayed_token: String, tick: int) -> bool:
	return stream.confirm(displayed_token, view(), tick, allowed)


func on_arrival(displayed_token: String, tick: int) -> bool:
	return stream.settle(displayed_token, view(), tick, allowed, record_observation)


func record_observation(command: Dictionary) -> bool:
	if allowed(command) != "":
		return false
	logged = true
	revision += 1
	return logged
```

## Unity and .NET

Create one `var world = new InteractionSession(1);` per world, then `var guide = new FieldNotes(world);`. Submit `var shown = guide.OnText("Log the redwood", 0);`. Show the button only if `shown.CanConfirm` is true. Capture that actual ticket on press and call `guide.OnConfirm(shown, 1)` when the player releases the button. On arrival call `guide.OnArrival(shown, 2)`. On manual takeover or scene exit call `guide.OnTakeover()`. The three numbers are separate instants on the game clock.

```csharp
using System;
using System.Collections.Generic;
using LSM.GameAI;

public sealed class FieldNotes
{
    readonly LiveCommands stream;
    bool logged;
    long revision = 1;

    public FieldNotes(InteractionSession world)
    {
        stream = new LiveCommands(world, new Dictionary<string, string[]>
        {
            ["observe"] = new[] { "observe", "log", "记录" }
        }, strictReference: true);
    }

    TurnContext View()
    {
        var items = logged ? Array.Empty<ObservedItem>() : new[]
        {
            new ObservedItem("tree_27", 1, "Redwood", new[] { "observe" },
                Array.Empty<string>(), new[] { "redwood", "红杉" }, 2f, .99f)
        };
        return new TurnContext("guide", revision, items);
    }

    public ScopedTurn OnText(string line, long tick) => stream.Ask(line, View(), tick);

    string Allowed(Interaction action) =>
        !logged && action.Target.Id == "tree_27" && action.Target.Generation == 1 &&
        action.Verb == "observe" ? "" : "unavailable";

    public bool OnConfirm(ScopedTurn displayed, long tick) =>
        stream.Confirm(displayed, View(), tick, Allowed);

    public bool OnArrival(ScopedTurn displayed, long tick) =>
        stream.Settle(displayed, View(), tick, Allowed, RecordObservation);

    bool RecordObservation(Interaction action)
    {
        if (Allowed(action) != "") return false;
        logged = true;
        revision++;
        return logged;
    }

    public void OnTakeover() => stream.Invalidate();
}
```

## Adapt the host

| Input | What the game supplies |
| --- | --- |
| Action | Stable ID and 1–32 literal phrases per action. The schema holds at most 128 actions. Dispatch by ID. Never interpret a text match as code. |
| Vocabulary | Use 1–64 ASCII characters from `[A-Za-z0-9_.-]` for IDs, tags and verb keys. Put “红杉” and other public names in `label` or `names`. Register “记录” as a phrase under `observe`. Tags and IDs are not vocabulary. |
| Actor and objects | One stream per actor on the game thread. Share a ledger per world. Apply occlusion, perception, team and permission filters before supplying items. Declare only currently available verbs. |
| Reference frame | Distance starts at the actor. Use player_distance for the player and horizontal increasing to the right. In C# pass the last two as dictionaries keyed by ID. Unqualified near/far uses the actor. Missing coordinates or a gap of at most 0.001 world units calls for clarification. |
| Offer | Set `offeredVerb` / `offered_verb` to `observe` only while answering a live “which tree?” question. Clear the offer when the topic changes or expires. |
| Freshness | Increase revision on relevant state or permission changes. Increment generation when replacing an object under the same ID. All actors share a monotonic clock. The default lifetime is 300 simulation ticks. |
| Effects | Check the world at confirmation and again at settlement. Callbacks are synchronous and cannot re-enter. The game verifies the effect. Reversing an effect that has already happened requires a game-specific compensating action. |

For shared claims in Godot, initialize `var ledger = preload("res://addons/gamecue_ai/interaction.gd").new()`, call `ledger.reset(1)` and share it via `configure(verbs, [], 300, ledger, true)`. On load, reset this ledger to a higher epoch and clear old UI. The C# counterpart is `world.Reset(2)`. Do not reuse tokens between independent worlds.

## Connect a sensor

With [Perception](PERCEPTION.md), prefer [ReviewCoordinator](COORDINATION.md) even with review disabled, the default. Give `turns.ask(line, frame)` the original frame. Confirm and settle with fresh original frames. The coordinator reads the tick itself.

The `LiveCommands` examples above build the view by hand. With a sensor, **resample before Ask, Confirm and Settle**. Check `frame.valid` and `eyes.is_current(frame, actor, epoch, revision, tick, sequence)` against the host's current stamp. In C# check `frame.Valid` and `eyes.IsCurrent(frame, actor, epoch, revision, tick, sequence)`. Rebuild `room` each time.

| Step | Godot | C# |
| --- | --- | --- |
| Build the view | `{"actor": frame.actor, "revision": frame.revision, "items": frame.items}` | `new TurnContext(frame.Actor, frame.Revision, frame.Items)` |
| Ask | `stream.ask(line, room, frame.tick)` | `stream.Ask(line, room, frame.Tick)` |
| Confirm | `stream.confirm(token, room, frame.tick, allowed)` | `stream.Confirm(shown, room, frame.Tick, Allowed)` |
| Settle | `stream.settle(token, room, frame.tick, allowed, record_observation)` | `stream.Settle(shown, room, frame.Tick, Allowed, RecordObservation)` |

The direct Godot view must have exactly three keys. Passing the whole frame to `ask` can return `stale / invalid_context`. A tick behind the shared ledger can yield `invalid_tick`. Use the simulation tick, never the sample sequence. For `smart_object.gd`, read `generation` after tree entry, including on reuse.

**Stop immediately.** On withdrawal, takeover or lost permissions call `stream.invalidate()` / `stream.Invalidate()`, hide Confirm and stop host movement. Never wait for a fresh sample or service reply. On a failed refresh, retire the old ticket and display the sample reason. Check for duplicate IDs or malformed fields on `invalid_live`, and reused sequence numbers or clock rollback on `stale`.

Use a **stable observation** for each decision. Raw sub-frame coordinate jitter will invalidate even a correct preview. For a moving actor, use stable game-defined interaction bands and separately verify precise position and collisions in the guard. A change of order alone is fine. Lost options, replaced objects or a material change of reference need a new preview. Invalidate a failed navigation attempt. Consent does not prove arrival.

## Which box does “left” mean?

The box on the left can be inspected. The one on the right can be inspected or painted. What should happen when the player says “paint the left box”?

| Policy | How it selects | Result in this room |
| --- | --- | --- |
| Strict reference (used here) | Locate the referent among all supplied, permitted observations, then check its verbs | Left box lacks paint. Return `clarify` without a ticket |
| Eligible first (compatibility default) | Filter by paint, then pick the leftmost remaining box | Only the right box qualifies. Preview it. Use for menus explicitly scoped to paintable boxes |

Prefer strict reference for pointing and shared names. Set the last Godot argument `strict_reference` to `true`, or use `new LiveCommands(world, verbs, strictReference: true)` in C#. The coordinator already does this. Neither policy can see a box the host omitted. If the player relies on a wider comparison than the public view supports, ask which box they mean.

### A missing object can change the meaning

- **Check the modifier.** When a shared noun now matches just one item, strict mode checks recognized nearby qualifiers against a contiguous phrase in its public label or aliases. “Gold chime” can yield `clarify / unresolved_modifier` when only a violet chime remains. The compatibility default skips this check for a bare noun label or a noun found only via an alias. A real tie can still require clarification.
- **Publish only known equivalents.** The [Star Chimes replay](../benchmarks/chimes08/README.md) lost four previously correct previews because “violet chime by Cygnus” differed from “Violet chime in Cygnus”. Add the complete phrase to that visible item's `names` only if the host treats both as equivalent. Never restore hidden names or send a failed modifier match for a second guess.
- **Discard an unresolved correction.** If only Iris is visible, “Scan Iris, actually Willow” can return `clarify / unresolved_modifier`. When a correction refers to a hidden object and the host cannot verify the final choice, retire the ticket, clear the offered verb and ask again. Never fall back to Iris.

**Wrong previews remain possible.** In [missing-object case 125](../benchmarks/absence08/README.md), the player corrected “tablecloth” to “blue sheet”. With the sheet absent, both strict hosts still suggested the tablecloth. The [record](../benchmarks/results/2026-12-14-absence08/summary.json) shows one substitution in 112 fixed-target removals per host. Even in full view, two of 109 previews were unwanted. The study stopped at preview.

## Size and boundaries

There is a hard cap of 128 observations per request. Filter with the host's spatial index and permissions first. Preserve plausible competitors for a shared name or distance. Ask for clarification when truncation would drop an equally plausible option. Prioritize cancellation and spread background work over frames. Godot can reuse a record only when its dictionary and all three child arrays are read-only.

`preview` suggests. `clarify` asks the player to narrow the options. Route `none` back to dialogue or another game input. On `cancel`, stop any asynchronous navigation or animation started by the game. `blocked` and `stale` cannot proceed. Even unrelated new input invalidates the previous ticket.

Density tests, language accuracy and player experience measure different outcomes. Exercise the largest rooms, duplicate names, cancellations, scene changes and reloads on your hardware. Evaluate separately with unseen player utterances. For embodied research, use local simulator observations and record proposals and outcomes for offline replay. Real machines require independent control and safety systems.
