# Using an observation to suggest a task

[简体中文](EMBODIED.zh-CN.md) · [Warehouse inspection](../examples/inspection/README.md) · [LiveCommands](COMMANDS.md) · [Roadmap](NEXT.md)

An operator sees two identical totes through the camera of an inspection station. “Flag the one closest to you.” The camera loses sight of the left tote for a moment. When it comes back, a different tote has taken its place. Even if the assistant understood the first request perfectly, the old tag must never land on the replacement.

**GameCue fits between perception and a proposed task.** A game, digital twin or recorded sensor feed provides a local observation. GameCue suggests an action and a target or asks a question. The operator and host decide whether to proceed. A separate observation tells the host what actually happened. A read-only adapter can simply log proposals for comparison.

The games and inspection program are deliberately small teaching examples. Version 0.8 adds [partial observations](PERCEPTION.md) and [optional review](COORDINATION.md) to the proposal and receipt workflow. The warehouse example writes an in-memory mark. No physical equipment receives commands. Cameras, manipulators, real-time control and hardware safety have not been validated.

## Reproduce a stale confirmation

1. [Run the inspection example](../examples/inspection/README.md) and follow the object generation between request, preview and confirmation. Replace an object with another carrying the same name. The old button must no longer authorize a write.
2. [Replay a different environment](INTERACTIONS.md) to see other kinds of failure. From the repository root, set `$engine` to the Godot 4.8 standard console executable.

```powershell
$trace = (Resolve-Path examples/cabin/replay.json).Path
& $engine --headless --path godot --script res://tests/simulate.gd -- $trace
```

3. Inspect the JSON after `GAMECUE_TRACE`. Read `observed` as the observation and `result` as the step outcome. Keep the `world` save snapshot in the evaluator. Passing the entire diagnostic record to a model would reveal hidden objects and private story state.
4. [Replay your own vocabulary and utterances](PLAYTEST.md). Count misunderstood requests, wrong targets, rejected confirmations and incorrect writes separately. A system can be right on 98% of its proposals while missing many valid requests.

## Split the work at observable boundaries

| Stage | What the host provides or checks | What happens when evidence is weak |
| --- | --- | --- |
| Observe | A separate permitted view per actor. Keep instance ID, generation, allowed verbs, names, distance and reference frame distinct. | Remove lost or expired targets. A sound can prompt another observation. It cannot identify an object on its own. |
| Interpret | Resolve short commands locally. Give a small model only the candidate descriptions it needs. | Ask about tied names or distances. Hand unrelated turns to dialogue. Keep cancellation and manual input independent of inference. |
| Preview | Display one action and one target. Bind the button to the receipt shown at press time. | Revoke on changes, reloads and replacements. Never let an old click confirm a newer preview. |
| Verify | Refresh observations before confirmation and completion. Check reachability and permission, apply one effect in the host and verify the result. | Record why a closed door or missing object prevented completion. Confirmation alone does not prove success. |

## Keep dense scenes understandable

Use the host's spatial index to query a room, region or field of view. Apply access and visibility filters. Keep plausible competing objects together. If you return just one of two equally near boxes, the parser loses the evidence it needs to ask a question. Strict reference mode can prevent silently substituting the right box for an unusable left box. [Compare the two policies](COMMANDS.md).

A view holds at most 128 items. Reuse spatial data but refresh observations and permissions. Update the index when an object or the point of view moves. Keep requests separate per actor and share a ledger per world. Advance the world epoch on reload and discard pending work. Under load, handle stops, takeovers and expiration first. Spread lower-priority work over frames. Keep language inference out of the frame loop.
The [final 16,384-object capture](../benchmarks/results/2026-12-14-scale-final/summary.json) uses 64 tiles and 64 actors, processed eight at a time on one thread. With 8, 32 and 128 local candidates per actor, batch P95 reached 4.837, 7.747 and 19.525 ms in Godot and 1.325, 1.452 and 2.317 ms in Unity Mono. With 128 candidates, 29/120 Godot batches exceeded 16.667 ms before rendering, physics, sensors or model inference. Start with eight and measure thread time, queue delay, missed targets and unauthorized effects on your device. Ask for more observations when the view is insufficient.

## A larger observer test

In the [0.8 perception study](../benchmarks/senses08/README.md), a host first selected a local view from **65,536** objects for each of **256** actors. Godot, Unity Mono and .NET each matched the independent visibility and permission rules on all 6,144 scripted observations. This checks filtering under known inputs. It tells us nothing about whether a camera detected the right object or a human utterance was understood.

For eight actors with 128 clear sightings each, the original Godot perception P95 was **31.686 ms**. In a separate [end-to-end logic experiment](../benchmarks/frames08/README.md), the dynamic eight-actor path with observation, confirmation, settlement and retries cost **149.581 ms** at P95 in the updated arm. Those costs overlap. Do not add them. None includes physical sensors or rendering.

Start with three layers.

1. **World index.** Track spatial cells, time, source and generation in the host. Edits invalidate the cell and its dependents. Keep the complete map out of model input.
2. **Observer.** Build one bounded, authorized view per actor. Keep ties and exclusions visible to your selection policy. If truncation would decide between two candidates, ask for a clearer view. Reuse immutable public descriptors only. Refresh position, instance and permission every time.
3. **Task.** Keep cancellation independent of the work queue. Send a reviewer only the current shortlist when explicitly enabled. Review can change a proposed task. It cannot reconstruct an unseen target or authorize a change. Log the result from a separate observer.

[Run the gallery audit](WORLDCHECK.md) before increasing the workload. It deliberately injects an effect after a cancellation. A test that only checks the text of the reply would miss that fault.

## Research with real-world observations

An offline evaluation can use authorized, de-identified sensor recordings. Preserve time, provenance and coordinate frames. Isolate personal data, raw images and full ground truth. Start with replay, then compare read-only recommendations against operator outcomes. Request a fresh observation when a reading cannot be verified. Keep equipment control, physical limits, manual stops and interlocks in independent, purpose-built systems.

The roadmap separates observation adapters, evaluation and multi-actor coordination into reusable modules. Version 0.9 targets provenance, expiry, per-actor memory and contention. Dedicated simulation and hardware adapter branches are possibilities once those interfaces stabilize. No robot driver ships here.

For design comparisons see [Habitat-Lab's environments and task evaluation](https://github.com/facebookresearch/habitat-lab#readme) and [LeRobot's observations and episodic datasets](https://github.com/huggingface/lerobot#readme). These examples require neither package.
