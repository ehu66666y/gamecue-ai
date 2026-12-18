# Let a player change their mind

[简体中文](TURNS.zh-CN.md) · [Setup and samples](README.md) · [Model adaptation](ADAPT.md) · [Test your game](field/README.md)

Try [Night Mix](DevKit/mixing/README.md). Raise the piano, change that to lowering it, then switch to the drums. Only **lower the drums** should remain on screen. All faders should stay put until approval. This tiny scene illustrates the wiring. A large game needs its own observations, names and full interaction traces.

## What the host needs to supply

Give the dialogue port the objects the character can currently perceive. Each instance needs a stable ID, generation, label, everyday aliases and the actions currently permitted. Keep legitimate shared names. When two items are both called a lantern and no other evidence distinguishes them, ask for clarification. Ground descriptions and relative directions in scene data. Never substitute another enabled object when the requested one disappears.

Separate sessions by speaker and controlled actor. Drop pending previews on restarts, actor changes and save loads. After a withdrawal, a confirmation object already held by the UI must fail. For a committed change, consult the [undo receipt](DevKit/reversible/README.md) to see whether a restore is still possible. A missing acknowledgement leaves the outcome unknown. Check the host state before attempting another effect.

## Six checks before shipping

| Check | Try this | Failure it can reveal |
| --- | --- | --- |
| Consecutive edits | Replace the action, then just the target. Try confirming both the first and last suggestions. | The new action applies to the old object. |
| Last-second withdrawal | Keep the original command. Append “Wait, disregard what I just said” or switch language to cancel. | The start of a long request wins over its end. |
| Reported speech | Put the same command on a sign and have the player read it aloud. | A quotation becomes an order. |
| Lost reference | Remove, duplicate, lock or respawn the selected instance under the same label. | A new instance inherits old authority. |
| Stale button | Insert a new turn before confirmation. Change the scene after confirmation. Deliver the old callback. | Out-of-order messages let a stale effect through. |
| Lost acknowledgement | Lose a reply after applying the change and redeliver it. | One request writes twice. |

The reader suggests an action and a target. For “watch out for the other objects”, a `caution_preview` reason does not establish collision clearance. The host must verify the trajectory, costs, story triggers and permissions. Decline the change if a required condition cannot be checked. Physical devices need independent control and protection. These samples do not validate actuators.

## Scope the checks to the change

- **New names or scenes.** [Check the vocabulary](CATALOG.md) and run `field.py` and `trials.py` with fresh wording. Ordinary prop renaming does not require training a foundation model.
- **New model or examples.** Run `adapt.cmd` to build a local candidate or `python -I -B -S adapt.py --plan` for a read-only plan. Review the summary and follow the [guide](ADAPT.md) to test a copy.
- **Changed approval, saves or networking.** Repeat the six checks in the actual game. An offline simulation cannot cover every callback, frame rate and save race.

Count an exchange just once for intent. Report valid request recall, wrong previews, withdrawals, mistakes under universal approval, unauthorized writes and duplicates separately. Record first-use and warm P95, the device and engine version. Cache hits, replay counts and host agreement each measure something different from accuracy on player speech.
