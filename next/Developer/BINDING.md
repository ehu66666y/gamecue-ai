# Track a target through a change of mind

[简体中文](BINDING.zh-CN.md) · [Revise or cancel](TURNS.md) · [Test your own scene](field/README.md) · [Developer kit](README.md)

Pick two objects in your game that share a name. A player says “Move the chair by the window.” As the companion turns, somebody carries that chair away. Another chair is available and movable. Choosing it would change what the player just approved. Require a new selection.

## Three checks for the host

| When | What the host does | When evidence changes |
| --- | --- | --- |
| Build a view | Register the instances an actor can perceive. Give each a stable ID, a generation, the names players use and its current actions. | Keep namesakes separate. If the view cannot resolve “by the window”, add an alias or a spatial reference and ask which one the player meant. |
| Take input | Give each actor a session. Start a draft when speech starts and submit the same draft when transcription completes. Invalidate the old approval when new input arrives. | Drop late transcripts. Questions, comments, silence and low confidence cannot count as consent. |
| Confirm and settle | Display the action and target. Pass that same preview object to confirmation. Observe again before settlement. Validate, apply and verify in the host. | Stop on replacement, lost eligibility or a changed precondition. Check the host on a lost receipt. Replaying a write can spend an item twice. |

### Engine entry points

| Event | [Godot](DevKit/Godot/addons/gamecue_reader/dialogue_port.gd) | [C#](DevKit/CSharp/Runtime/DialoguePort.cs) |
| --- | --- | --- |
| Synchronous text | `ask(text, tick)` | `Ask(text, tick)` |
| Start speech → receive transcript | `begin(tick)` → `submit(handle, text, tick)` | `Begin(tick)` → `Submit(handle, text, tick)` |
| Player approval → settlement | `confirm(displayed, tick)` → `settle(displayed, tick)` | `Confirm(displayed, tick)` → `Settle(displayed, tick)` |
| Immediate interruption | `stop()` | `Stop()` |

Show the confirmation control only for a `preview`. Settle only after successful confirmation. Share one monotonic clock. The default window lasts 180 host ticks. Follow-ups cannot extend it. After a write, see [receipts for reversible actions](DevKit/reversible/README.md).

## Change one thing at a time

- **Wording**. Start with a request, correct the target, then comment on the original. Reverse the two names and try again. The last noun can be the subject of an explanation. Turn the same request into reported speech, a condition and a cancellation. Look for unwanted previews.
- **Scene**. Keep the words fixed. Remove each instance in turn. Record wrong selections while the target is present and substitutions when it is gone. Then leave the original visible but withdraw its permission. Filtering names by capability too early can select a namesake.

The [field tools](field/README.md) keep your catalog, utterances and answers separate. The lightweight reader scores action and object mentions locally. Instances can change without a new fit. If players use a different vocabulary, check the aliases first. [Model preparation](ADAPT.md) checks optional replacements. The supplied scenes illustrate integration. Test your own spatial references and keep real-world control and safety verification separate.
