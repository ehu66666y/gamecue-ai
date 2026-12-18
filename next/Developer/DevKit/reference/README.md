# Which umbrella is closest to it?

[简体中文](README.zh-CN.md) · [Rain Lane](../demo/README.md) · [Movement and takeover](../control/README.md)

A red umbrella is next to a lantern. A blue one is next to a plant. The assistant stands by the blue one. The player points at the lantern and asks for the umbrella closest to **it**. Using the assistant's distance would point at the wrong umbrella. `ReferencePort` uses explicit possible references in an actor's current observation. The game still verifies and applies the change.

## Observation contract

- Bind a separate `SpeechReader` to each actor. Share one scene ledger. The host filters visibility and authority. It may derive possible references from a recent gesture, a sensor or a prior dialogue choice. Keep hidden names and locations out of the frame.
- Pass at most 128 visible items and eight possible references. Identify each position by ID and generation. Use one local coordinate system, with z equal to zero for a 2D game. Distances are Euclidean. The absolute tolerance defaults to 0.001 of the same unit.
- Use one monotonic clock. The observation is valid for `observed_at <= tick < expires`. Read the same observation while still valid. Do not renew its timestamp on every read. Advance revision when scene state, visibility or permission changes. Reset the ledger with a higher epoch and recreate the port after loading a save.
- Check reachability, ownership, resources and game rules at the moment of use. The guard returns an empty string to allow. The write callback returns true only on verified success. Use a single game thread and handle external transactions separately.

## Wiring

Godot 4.8 uses a callable that returns the following structure. The ordinary `frame` contains `actor`, `revision` and `items`. Each position row is ID, generation, x, y, z. All three IDs below belong to the visible frame. Declare verb `give` with alias `hand`. See `Godot/samples/umbrella_world.gd` for the runnable host.

```gdscript
var observation := {
    "frame": frame, "observed_at": 100, "expires": 180,
    "references": ["lamp"], "tolerance": 0.01,
    "points": [["lamp", 1, 0, 0, 0], ["red", 1, 1, 0, 0], ["blue", 1, 4, 0, 0]]
}
var port := preload("res://addons/gamecue_reader/reference_port.gd").new(
    reader, func(): return observation, check, apply_and_verify)
var view := port.ask("Hand me the one closest to it.", 101)
```

C# uses `LSM.GameAI.Cooperation` and a callback returning a `ReferenceFrame`. The full working example is `CSharp/Samples/UmbrellaCounter.cs`.

```csharp
var snapshot = new ReferenceFrame(frame, 100, 180, new[] {
    new ReferencePoint("lamp", 1, 0, 0),
    new ReferencePoint("red", 1, 1, 0),
    new ReferencePoint("blue", 1, 4, 0)
}, new[] { "lamp" }, 0.01);
var port = new ReferencePort(reader, () => snapshot, Check, ApplyAndVerify);
var view = port.Ask("The one closest to it.", 101, "give");
```

## Keep the exact view behind each button

| Result | Host response |
| --- | --- |
| `clarify / which_reference` | Show the possible reference objects. Call `Select(view, id, tick)` on the player's explicit choice. |
| `clarify / which_object` | Distances tie within tolerance. Ask the player to choose among the offered items. |
| Other `clarify` with no options | Ask the player to point, narrow the scope or refresh the observation. |
| `preview` | Display the action and target. Call `Confirm(view, tick)` to reserve only after player confirmation. Later call `Settle(view, tick)` once with the same view. |
| `cancel`, `none`, `stale` | Do nothing. Call `Stop()` directly on manual control, unload and edits. |

GDScript uses `select`, `confirm`, `settle` and `stop`. An old button must retain its original view. Rebinding it to the latest view defeats the identity check. The host is responsible for the truth of all reported positions and permissions.

When all plausible references yield one common winner, a preview is possible. Otherwise the adapter asks about the reference or the tied objects. It requires positions for all candidates involved in the comparison. A changed snapshot, generation, authorization, ledger, deadline or input invalidates outstanding work. An ambiguous public name cannot yield a custom receipt. This grammar handles a bounded set of Chinese and English nearest-object requests. More complex multi-hop language needs additional host evidence.

In an extracted kit, run `python -I -B -S run.py --check` to exercise the .NET lifecycle. Add `--engine` for Godot and `--editor` for Unity managed tests.
