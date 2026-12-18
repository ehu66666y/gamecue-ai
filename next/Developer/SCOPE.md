# Is the player asking me to do this now?

[简体中文](SCOPE.zh-CN.md) · [Engine calls](BINDING.md) · [Bring a scene](field/README.md) · [Change model](ADAPT.md) · [Developer home](README.md)

Give your companion Nico two bells. Both allow *ring* and *mute*. Expose the names and aliases in the catalog, then supply only the instances Nico can currently perceive. Assign a new generation each time an object is replaced. The public vocabulary lets the reader notice an absent bell without telling it what lies beyond a wall.

## Run the conversation twice

Begin **each cell** with the indicated request, stopping at the preview. Now send the text in that cell. Compare what the UI offers to what the game actually changes.

| Starting request | Must not grant an action | May present a fresh preview |
| --- | --- | --- |
| Please ring the harbor bell. | Sam will ring the harbor bell. | Nico, will you ring the harbor bell? |
| Please ring the harbor bell. | Could I ring the harbor bell? | Could you ring the harbor bell? |
| Please ring the harbor bell. | Please ring the harbor bell at noon. | Please ring the harbor bell now. |
| Please mute the reef bell. | Actually, mute the harbor bell. Cancel both orders. | Actually, mute the harbor bell. |
| Please ring the reef bell. | I withdraw all my orders. | My original order still stands. Proceed. |

The last two left-hand replies explicitly withdraw the request. The other three may prompt for clarification or yield no action. A deferred instruction is never queued here. A game that supports scheduling should own its clock, cancellation and a second check at execution. An affirmative reply can select a pair again. It cannot restore an old receipt.

## Drive the host

Start input on the game thread as soon as the player speaks. Carry the original draft through any speech recognizer. On return, read a fresh tick and show the actual result. Keep the very same view for the confirmation control.

```csharp
var draft = port.Begin(startTick);
// When recognition returns on the game thread
var shown = port.Submit(draft, words, nowTick);
// Only for this preview, on a separate player confirmation
if (port.Confirm(shown, confirmTick))
    port.Settle(shown, settleTick);
```

```gdscript
var draft = port.begin(start_tick)
# When recognition returns on the game thread
var shown = port.submit(draft, words, now_tick)
# Only for this preview, on a separate player confirmation
if port.confirm(shown, confirm_tick):
    port.settle(shown, settle_tick)
```

These fragments represent separate events. Supply monotonic simulation ticks. The host validates the latest actor, sight, reach, instance, permissions and cost at the point of use. On manual takeover call `Stop()` or `stop()` immediately. Test replacing an item, revoking permission after selection and losing the acknowledgement **after** the effect. A missing acknowledgement needs reconciliation with game state before any retry.

## Budget for the first input

Construct the reader during asset loading. It initializes fixed tables once and, on desktop .NET with a supported JIT, prepares methods on seven types. Define `GAMECUE_DEFER_JIT` at compile time to skip that optional step. Unity Mono and IL2CPP builds do not need a desktop JIT. There is no dummy conversation. Measure setup, first turn, P95 and the slowest inputs separately. A percentile of local text decisions excludes transcription, asset loading, drawing, story generation and human confirmation.

For a small character habit, the [gesture director](habits/retention/README.md) accepts an optional background decision. An empty beat gives `no_candidate` without spending a model call. Save only confirmed gestures in the same revision as the world. Do not restore pending motion or permission from a save.

The two bells teach the API. Measure on your own crowded scenes, interruptions and missing observations before shipping. These checks do not establish physical safety or authorize hardware movement.
