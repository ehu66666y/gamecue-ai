# Which terminal should the guide scan?

[简体中文](COORDINATION.zh-CN.md) · [C# example](../examples/coordination/Program.cs) · [Godot example](../examples/coordination/main.gd)

**Learning example for games and embodied simulations.** A guide sees a blue terminal at the window and an amber one at the door. A simulated player can accept a preview or say “stop”. The only effect is one in-memory note. The example uses tiny hand-written vectors and a fake asynchronous reviewer. It needs no model, server, account or network.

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
| “Scan the amber terminal” without a service or permission to share | Location ties. Ask for clarification without sending anything. |
| Same line with the fake service | The callback echoes the top rank once. Show a fresh preview. |
| Simulated player accepts, then settlement repeats | Write one note. Reject replay. |
| The terminal leaves view before confirmation | Reject the stale selection. |

## Connect a game

1. Replace `Observe` with an actor's [current, permitted view](PERCEPTION.md). Share one `InteractionSession` per world. Give each actor its own `Perception` and `ReviewCoordinator`. Advance the sample sequence every time. Change the revision when the scene changes and the generation when an ID is reused. Build `TurnContext` from that frame. Godot uses the equivalent fields on the frame.
2. `Ask` handles the original input locally. The example only reviews ambiguous turns with at least two eligible choices. Keep every eligible ID on the host and expose only approved labels. Bind [scene attributes](SCENE-REFERENCE.md) and label vectors to the original choices. `AttributeEvidence` and `SceneReference` count as one family. A weak or split vote can request advice. Invalid evidence yields no preview.
3. Return to the game thread before `Finish`, `Confirm` and `Settle`. Sample again at each step. Ignore a null or empty result from a retired job. Wire `Confirm` to a deliberate press on that exact preview. Recheck permissions in both guards. Invalidate on takeover, unload or permission changes. The host must authorize and verify the effect independently. Test cancellation, occlusion and replay in your own game. Keep physical actuators outside this example.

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
