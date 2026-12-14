# Which terminal should the guide scan?

GameCue AI 0.8.0 · LSM · [简体中文](COORDINATION.zh-CN.md) · [C# example](../examples/coordination/Program.cs) · [Godot example](../examples/coordination/main.gd)

**A simple tutorial for games and embodied simulations.** A guide sees a blue terminal at the window and an amber one at the door. A simulated player can confirm a preview or say “stop”. The only effect is one in-memory note. Handwritten vectors and a fake callback let you learn the steps offline. The six checks cannot predict accuracy on complex data or performance on a physical machine.

## Run offline

From the source root, use Python 3 and the .NET 10 SDK. The first command runs C#. The second adds Godot 4.8 and compares all six outcomes. Replace the last `godot` with your console executable path if needed. Add `--godot-only` to skip .NET.

```sh
python examples/coordination/run.py
python examples/coordination/run.py --godot godot
```

The [runner](../examples/coordination/run.py) builds in a temporary folder under `.artifacts` and stages a separate headless Godot project. It exits with an error if a check fails.

| Event | Expected result |
| --- | --- |
| “Scan the amber terminal at the door” | Color and location agree. Preview the amber terminal without contacting the reviewer. |
| “Stop” | Retire the receipt immediately. A delayed press cannot confirm it. |
| “Scan the amber terminal” without a service, or “扫描琥珀色终端” without sharing permission | Location ties. Ask for clarification without sending either line. |
| Short English request with the fake service | The callback echoes the top rank once. Show a fresh preview. |
| Simulated player accepts, then settlement repeats | Write one note. Reject replay. |
| The terminal leaves view before confirmation | Reject the stale selection. |

## Start with local commands

Share one interaction ledger per world. Give each actor its own [Perception](PERCEPTION.md) and `ReviewCoordinator`. Use the coordinator even when review is off, the default. It checks frame identity and uses strict reference. Start with `new ReviewCoordinator(world, eyes, verbs)` in C# or check that `turns.configure(world, eyes, verbs)` succeeds in Godot after `world.reset(1)`.

| Step | Godot | C# |
| --- | --- | --- |
| Read local input | `turns.ask(input, frame)` | `turns.Ask(input, frame)` |
| Player accepts the displayed preview | `turns.confirm(shown.token, fresh, guard)` | `turns.Confirm(shown, fresh, Guard)` |
| Verify and write once | `turns.settle(shown.token, latest, guard, record)` | `turns.Settle(shown, latest, Guard, Record)` |

Use the original frame from that actor's sampler, never a copy or the three-field [LiveCommands](COMMANDS.md) view. Sample again before each transition on the game thread. Increase the sequence even within one tick. Recheck permissions in both guards. Only settle after confirmation succeeds.

Give Stop its own input handler. Call `turns.invalidate()` / `turns.Invalidate()` synchronously and stop host navigation and animation. Do the same on takeover, unload or permission loss. Never wait for a service or a valid frame. A failed sample can turn even “stop” into `stale / invalid_frame`. Disable confirmation and show the original sample reason, such as `invalid_live` or `stale`.

## Add a second opinion

The example opts in with `true` and reviews ambiguous turns with 2–8 eligible choices. Call `begin_review` / `BeginReview` on the **same frame** as Ask. Include each candidate once. Use distinct approved labels of at most 120 UTF-16 units and keep real IDs local. Over eight choices, ask the player to narrow the request.

1. Read tags only from the current offered item at `rank - 1`. The example maps `hue.amber` to `["amber", "琥珀色"]` as **one** [attribute](SCENE-REFERENCE.md). Give each other property its own group. Omit unmapped tags and never recover properties from a hidden inventory. Put public object names such as “终端” in `names`, and action phrases such as “扫描” under `scan`.
2. Publish features and label vectors in the original choice order. `AttributeEvidence` and `SceneReference` count as one family. Weak or split votes may request advice. Invalid evidence yields no preview.
3. Return to the game thread and resample before `finish` / `Finish`. Ignore an empty or null result from an obsolete job. A new preview still needs a deliberate player press.

## Replace the two fixtures

Pass a fast local `string → float[]` encoder in place of `Encode`. The example calls `ReviewVote.Cosines` on the current request text and one vector per choice in original order. Its floor of 9000 means 0.90. Its margin of 1000 means a 0.10 lead. Calibrate on your own inputs and avoid counting the same model twice. Precompute slow embeddings off the game thread and discard stale results.

No client is needed for local agreement. To opt into review, create one client per verified broker lifetime. Supply a fresh private capability at runtime. Pass a separately approved, redacted line only with permission. Omit that line to keep the service disabled. These calls use the helpers in the examples.

```csharp
using var client = new LoopbackReviewClient(verifiedPort, capability);
var shown = await TerminalReview.ProposeAsync(turns, Observe, input, localEncoder.Encode, client, approvedText);
```

```gdscript
var client := Client.new()
root.add_child(client)
var ready := client.configure(verified_port, capability)
var shown := await propose(input, Callable(local_encoder, "encode"), client if ready else null, approved_text)
```

The client talks only to the [loopback broker](REVIEW-CLIENTS.md). The broker operator selects [local GGUF](LOCAL-REVIEW.md), a [LAN model or HTTPS API](REVIEW.md). Keep provider keys out of games and saves. The offline callback only exercises the protocol. It provides no measure of model quality.
