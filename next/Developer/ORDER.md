# Which bell should ring?

[简体中文](ORDER.zh-CN.md) · [Developer home](README.md) · [Hook up the engine](BINDING.md) · [Cases](field/orders.json)

Run the tutorial from the extracted developer directory with Python 3.11+ and .NET 10. It does not call an AI service. Give each run a new output path.

```powershell
python -X utf8 -I -B -S order_check.py --out bells.json
```

Add `--engine $engine` for the Godot 4.8 console binary or `--editor $editor` for the Unity 2022.3 editor executable. The latter uses Unity's bundled Mono outside Play Mode. Hold the output JSON for comparison. The script reports P95, including the initial call. Supply `--require-timing` to require a P95 of at most 1 ms for these 24 turns. On a shared CI runner we require every semantic and authority check and report timing separately. Visual effects, transcription and story generation are outside the timer.

## The prior is a pending preview

Two bells share an alias. The harbor bell is near the actor. The reef bell is farther away. The actor has seen both. Each row starts fresh and checks both the first request and the player's reply.

| Pending request | Reply | Expected result |
| --- | --- | --- |
| Ring the harbor bell | Don't ring the harbor bell. Just mute it instead. | A fresh preview to mute the same bell |
| Mute the harbor bell | Leave the harbor bell alone. Ring the other bell instead. | Ring the reef bell, pending confirmation |
| Mute the reef bell | Let's start over. The reef bell or the harbor bell? Mute the second one. | Mute the harbor bell. Count in speech order |
| Mute the reef bell | Let's start over. The reef bell or the harbor bell? Mute the one on my list. | Ask which bell. The list is private |
| Mute the harbor bell | The script says “cancel the entire order”. I'm telling you to mute the reef bell. | The reported cancellation carries no permission. Preview the separate request |
| Ring the harbor bell | Don't ring the harbor bell. Just mute it instead. No, cancel the whole order. | Withdraw the proposal. No write |

## Replace the two bells

1. Copy [the scene](field/orders.json) outside the kit. Change verbs, aliases, stable IDs, instance generations and what the actor can perceive. Keep shared words shared. Use a new generation when an item respawns.
2. Decide the expected pair in `seeds` for each opening line before you run the reader. Then label each reply. Use the [separate prepare, capture and score commands](field/README.md) with `trials.py`. The canned tutorial is an integration check. It cannot estimate accuracy in your game.
3. Include indistinguishable items, a player changing targets twice, a quoted command, a stop after a correction, a disappearing target and a late acknowledgement. A visible draft must retire on manual control, a changed observation or a scene transition. Confirm only the new pair. Use [receipt tests](TURNS.md) for retries and write conflicts.
4. A cancellation revokes pending work. Reversing a completed world effect requires an explicit host-defined undo operation. Keep irreversible changes behind approval. Ambiguous word roles may elicit a clarification even if a human knows the intended verb.

The 24 conversations use 12 lines per language and 16 simulated host schedules. Repetition does not produce 384 independent players. No physical hardware is controlled.
