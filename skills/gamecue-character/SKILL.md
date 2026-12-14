---
name: gamecue-character
description: "Build interruptible NPC habits and optional help prompts in Godot with GameCue AI behavior heads and micro-motion. Use for individual character reactions, attention cues, cooldowns, rig offsets and cancellation tests. 适用于 GameCue 角色习惯、主动提示、微动作与打断测试。"
---

# Give a character a repeatable habit

Choose one observable cue, one character response and one condition that suppresses it. Start from **Rain at Pier 7**. In the Godot demo ZIP, open `res://habits/habits.tscn` and press F6. In the source checkout, inspect `examples/habits/habits.gd` and `examples/habits/harbour.gd`. The demo pack stages this scene separately from the plugin.

## Keep observation, choice and animation separate

1. **Observe only what the NPC can perceive.** Use one `behavior_heads.gd` instance per observed subject. Feed up to 32 events from the last three seconds in chronological order, all for the same subject. Each event carries `ms`, `subject`, `visible` and `cue`. Use one monotonic clock for events and sampling. Drop hidden observations and cancel the prompt when visibility is lost.
2. **Load a profile once.** Call `heads.load_profile("res://data/behavior.json")` in the demo. For the developer add-on, check `res://gamecue_examples/behavior.json`. Include the chosen JSON in the game export. On load failure disable the optional suggestion and preserve the host's authored behavior.
3. **Offer help only when relevant.** On a new observation, call `heads.suggest(events, now_ms, cooldown_ms)`. Show the prompt while `heads.pending(now_ms)` is true. Call `heads.cancel()` on refusal, acknowledgement, interruption or loss of eligibility. Keep the cooldown. The demo uses 5000 ms. A positive score permits an offer only. A busy actor or occupied hands can still veto it.
4. **Give the actor a choice.** Keep a data mapping from cue and character state to allowed intents. The same opportunity can prompt a caring character to adjust a hat brim, a friendly one to nod, or a reserved one to glance. Let the designer change the mapping and timing without retraining the suggestion head. Require a separate host decision for movement, inventory or story effects.

## Layer the response onto a rig

Use one `res://addons/gamecue_ai/micro_motion.gd` instance per reacting actor. Configure authored intents once per actor setup. For example, a short nod can use this specification.

```gdscript
var motion := preload("res://addons/gamecue_ai/micro_motion.gd").new()
var pose := {}

func setup_habit(actor_id: String, revision: int) -> void:
    motion.configure(actor_id, revision, [{
        "id": "nod", "channel": "nod", "amount": 0.4, "priority": 1,
        "attackMs": 180, "holdMs": 90, "releaseMs": 240, "validForMs": 200
    }])
```

Send an approved intent with `motion.try_offer({"actorId": actor_id, "revision": revision, "sequence": seq, "intentId": "nod", "issuedMs": now_ms}, now_ms)`. Increase the sequence within each revision. Sample `motion.sample_into(now_ms, pose)` each frame. Map the supported gaze, nod, blink, shift or breath channel onto a bounded offset from the current base animation. Recompute from that base every frame to prevent drift. Keep classification off the frame loop.

On interruption, advance the actor revision, call `motion.reset(new_revision)`, clear the applied offset and discard pending offers from the previous revision. Keep the clock moving forward. Consult `docs/MOTION.md` for repeated clips and `docs/BEHAVIOR.md` for profile inputs and validation.

## Check both the reaction and its absence

With the teaching profile, compare a visible `need` then `look_back` separated by 650 ms against `pause` then `look_back` and an 80 ms burst. Expect only the first pair to offer help. Repeat with blocked sight, occupied hands, a refusal followed by another cue inside cooldown, and an interruption midway through the nod. Check a second actor for leaked state. Confirm the pose returns to the underlying animation and no item changes hands.

From the source checkout root, use Python and an existing Godot 4.8 console executable assigned to `$engine` in PowerShell.

```powershell
python tools/gamecue_fit/behavior.py --check
python tests/behavior.py
& $engine --headless --path godot --script res://tests/behavior.gd -- --validation
```

Require successful exits and a `GAMECUE_BEHAVIOR` summary with positive checks, `failures=0` and no script errors. Verify the actual rig and interruption in the target scene separately. Report the profile path, cue mapping, cooldown, suppressed cases and observed motion. Distinguish teaching data from measured player behavior.
