---
name: gamecue-acting
description: "Use for a character who sometimes gestures while speaking, per-save acting habits, an optional background story reviewer and frame-level pose weights in a GameCue Godot or Unity project. 用于接入按剧情选择的微动作、表演习惯与渲染回执。"
---

# Add optional acting to an existing character

Locate the GameCue developer kit containing [GesturePerformance](../../performance/README.md) and its [中文接入指南](../../performance/README.zh-CN.md). Use one copy of the runtime in the project. The generated sample includes the same classes as the plug-in. Import only the missing sample components when the runtime is already installed.

Find the speech event, the final pose mixer and the host's proof that the character was visible. Preserve the existing animation. Use a disposable save for development. Choose one optional gesture with a clear reason for silence, such as an occupied hand. Use the host's own dimensions, ranges and allowed bones.

- Build the matching example in a fresh folder with `python -I -B -S performance/sample/build.py --engine godot --out PATH` or `--engine unity`. Follow its sample's time units, settings, moment catalog and profile format.
- Create one performance instance per world, save slot and actor. Start with explicit local-only settings. Call `Begin` once with a new revision, allowlisted choices, remaining duration and monotonic time. Never stall the voice or request inference on every frame.
- On each frame check visibility, permission and pose compatibility again. Apply the current weight over the base animation, including zero. Interrupt on a cut, stale context or input takeover. A hand holding an item cannot be reused even if the earlier review accepted its gesture.
- Record `ConfirmVisible` for the exact ticket only after the pose has actually contributed to a visible frame. Keep deliberate stillness, model denial, missed deadline and an unseen pose distinct. Use the versioned capture and restore calls. Reusing a save must never replay a pending ticket.
- When the user chooses an authorized local story worker, let it decide whether the offered gesture fits. Feed it allowlisted markers. Leave articulation to the small motion model. Do not attach either output to gameplay effects, world writes, sensors or actuators.
- For different performances of the same line, use the [context profile](../../performance/delivery/README.md) and its [example](../../performance/delivery/context.json). Compile trusted descriptions offline. Pin the resulting digest independently. Include only observed facts for this actor. Compare a changed plot, a new witness event, a stale observation and a conflicting hint before enabling it.

Use `performance/check.py` to check the available back ends. Rehearse a support/avoid pair, a line cut during review, a duplicate visibility callback, a late answer and a hand becoming busy during an accepted pose. Report unwanted and missed gestures separately, plus the game-thread cost and background delay. Headless receipts and managed checks do not validate camera visibility, device performance or animation quality in the actual game.
