# Connect one action in your own game

This deliberately small **teaching example** lets a player ask a field guide to log a redwood. The player confirms the preview. Only when the guide arrives does the game write the observation. A Boolean stands in for the journal. Navigation, animation, saving and perception belong to the game.

To change worlds, declare the action words, supply the objects the actor can currently perceive and use, and apply the effect under your own rules. Adding an instance, renaming it or changing rooms needs no retraining. Short English and Chinese commands run locally with no download or API key. New phrasings, plot conditions and long conversations need further context or review.

## Install and see a preview

- In Godot 4.8, copy the add-on so its path is `res://addons/gamecue_ai/`. Attach the following script to a Node in an empty scene. Running it prints `preview observe tree_27` and leaves the journal empty.
- In Unity 2022.3, install the local Unity tarball with Package Manager. Save the C# sample as `FieldNotes.cs`. A standalone .NET host can reference the .NET Standard 2.1 GameCue AI SDK instead.

## Godot

Capture the displayed `offer.token` on button down. Pass that token and the current simulation tick to `on_confirm` on release. Only start navigation if it returns true. Pass the same token to `on_arrival` at the destination. Keep text submission and consent separate. Call `stream.invalidate()` on takeover, scene change or cancelled navigation.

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
        stream.Settle(displayed, View(), tick, Allowed, action =>
        {
            if (Allowed(action) != "") return false;
            logged = true;
            revision++;
            return logged;
        });

    public void OnTakeover() => stream.Invalidate();
}
```

## Adapt the host

| Input | What the game supplies |
| --- | --- |
| Action | Stable ID and 1–32 literal phrases per action. The schema holds at most 128 actions. Dispatch by ID. Never interpret a text match as code. |
| Actor and objects | One stream per actor on the game thread. Share a ledger per world. Apply occlusion, perception, team and permission filters before supplying items. Declare only currently available verbs. IDs do not serve as aliases. |
| Reference frame | Distance starts at the actor. Use player_distance for the player and horizontal increasing to the right. In C# pass the last two as dictionaries keyed by ID. Unqualified near/far uses the actor. Missing coordinates or a gap of at most 0.001 world units calls for clarification. |
| Offer | Set `offeredVerb` / `offered_verb` to `observe` only while answering a live “which tree?” question. Clear the offer when the topic changes or expires. |
| Freshness | Increase revision on relevant state or permission changes. Increment generation when replacing an object under the same ID. All actors share a monotonic clock. The default lifetime is 300 simulation ticks. |
| Effects | Check the world at confirmation and again at settlement. Callbacks are synchronous and cannot re-enter. The game verifies the effect. Reversing an effect that has already happened requires a game-specific compensating action. |

For shared claims in Godot, initialize `var ledger = preload("res://addons/gamecue_ai/interaction.gd").new()`, call `ledger.reset(1)` and pass the same fourth argument to `configure(verbs, [], 300, ledger)`. On load, reset this ledger to a higher epoch and clear old UI. The C# counterpart is `world.Reset(2)`. Do not reuse tokens between independent worlds.

Use a **stable observation** for each decision. Raw sub-frame coordinate jitter will invalidate even a correct preview. For a moving actor, use stable game-defined interaction bands and separately verify precise position and collisions in the guard. A change of order alone is fine. Lost options, replaced objects or a material change of reference need a new preview. Invalidate a failed navigation attempt. Consent does not prove arrival.

## When the closest object cannot act

The box on the left can be inspected. The one on the right can be inspected or painted. What should happen when the player says “paint the left box”?

| Policy | How it selects | Result in this room |
| --- | --- | --- |
| Strict reference (used here) | Locate the referent among all supplied, permitted observations, then check its verbs | Left box lacks paint. Return `clarify` without a ticket |
| Eligible first (compatibility default) | Filter by paint, then pick the leftmost remaining box | Only the right box qualifies. Preview it. Use for menus explicitly scoped to paintable boxes |

Prefer strict reference for pointing and nearby objects sharing a name. Use `configure(verbs, [], 300, ledger, true)` in Godot or `new LiveCommands(world, verbs, strictReference: true)` in C#. If the host already dropped the left box from the observation, neither policy can tell it existed. Recheck permissions on confirmation and on settlement.

## Size and boundaries

There is a hard cap of 128 observations per request. Filter with the host's spatial index and permissions first. Preserve plausible competitors for a shared name or distance. Ask for clarification when truncation would drop an equally plausible option. Prioritize cancellation and spread background work over frames. Godot can reuse a record only when its dictionary and all three child arrays are read-only.

`preview` suggests. `clarify` asks the player to narrow the options. Route `none` back to dialogue or another game input. On `cancel`, stop any asynchronous navigation or animation started by the game. `blocked` and `stale` cannot proceed. Even unrelated new input invalidates the previous ticket.

Density tests, language accuracy and player experience measure different outcomes. Exercise the largest rooms, duplicate names, cancellations, scene changes and reloads on your hardware. Evaluate separately with unseen player utterances. For embodied research, use local simulator observations and record proposals and outcomes for offline replay. Real machines require independent control and safety systems.
