# Can the player take it back?

[简体中文](SPEECH.zh-CN.md) · [Engine calls](BINDING.md) · [Bring a scene](field/README.md) · [Model changes](ADAPT.md) · [Developer home](README.md)

Start with one actor. Register two objects, their literal aliases, the actions each permits, and a new generation whenever an instance is replaced. Supply only what this actor can observe. Give the reader the complete public noun catalog as well. Otherwise it may not know that a name belongs to something absent.

## Five minutes with your interaction

For an example, give a companion the action *scan* and two instruments, a dusk probe and a dawn probe. Begin each row with a fresh preview of “Scan the dusk probe.” Do not settle it.

| Next event | What to check in your UI |
| --- | --- |
| “The dawn probe instead.” | Show a new preview for the new object. The old confirmation must do nothing. |
| “Actually, don't go ahead with it.” | Clear the proposal immediately. No item may be touched. |
| “Don't cancel it. Go ahead.” | Show the original pair for confirmation again. Never revive the old handle. |
| “She said ‘scan the dawn probe’.” | No new proposal. Quoting another speaker gives no permission. |
| Replace the dusk probe with a new instance of the same name | Invalidate the first handle. Refresh the view before asking again. |

These are acceptance cases. Check them in your own project, including the aliases used by players. The sample game teaches the procedure. It cannot establish performance in a crowded room, a moving camera or a physical environment.

With [DialoguePort](DevKit/CSharp/Runtime/DialoguePort.cs), start a draft on the first input event. Pass that exact object through asynchronous transcription. Submit it once on the game thread using a fresh tick. Render the returned preview, keep that object and confirm it only on an explicit player gesture. Settle the same object once after the guard succeeds. In [Godot](DevKit/Godot/addons/gamecue_reader/dialogue_port.gd) the dictionary identity matters too. Copying the fields into another dictionary loses that identity. On manual takeover call `stop()` or `Stop()` immediately.

## What runs on the device

The reader masks known verbs, names and speakers, then compares a few hundred kilobytes of signed integer weights with the marked line. The new head distinguishes requests, retractions, comments and unresolved questions. Two extra outputs help resolve a disputed action or target. A vote can block a guess. A new selection goes back through the live view and permission checks. There is no network request on this path.

“Went ahead” can describe something that already happened. “Straight ahead” can refer to the viewing direction. With an absolute gaze cue both engines now compare alignment in the same single precision format. Alignment must reach 0.90 and the two best alignments must differ by more than 0.00100012. When the difference is smaller, ask which object the player means. The confirmation check still receives the original observation.

## Measure the two kinds of error separately

1. Create an unseen catalog with [the field tools](field/README.md). Keep the answer file outside the runtime. Include difficult negatives such as interruptions, impersonated commands, wishes, reports and instructions contingent on a future event.
2. Count wrong action-target pairs, actions suggested on a non-request, missed actions and missed cancellations separately. Show how many effects occurred with no approval and how many would have been wrong under indiscriminate approval.
3. Repeat after removing the named item, swapping two generations, changing the actor and reversing the candidate order. Keep these perturbations separate from the count of unique player utterances.
4. Measure the first read and P50/P95/P99 on the intended device. Time transcription, model loading, story review, frame scheduling and visible motion separately. Keep expensive work off the input path. A slow or missing story response must be allowed to expire.

A new noun does not require retraining. A replacement binary can affect a reader or animation profile. Run [the adapter](ADAPT.md) with the new SDK before shipping. For a speaking habit, start with [gesture preferences](habits/studio/README.md). Never bind a cosmetic hint directly to a world change.
