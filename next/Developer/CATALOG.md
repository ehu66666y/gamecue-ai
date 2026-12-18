# Check player vocabulary before adding a prop

[简体中文](CATALOG.zh-CN.md) · [Developer kit](README.md) · [Record and score](field/README.md) · [Change models](DevKit/SWAP.md)

For new props or actions, start with the words your players will use. From Developer, run this Python 3.11+ check without launching a game, reading a model or contacting a service.

```powershell
python -I -B -S check_catalog.py field/episodes.json --out vocabulary.json
```

Keep the original. Copy the `worlds` array in the [sample](field/episodes.json), or pass one scene object. Use UTF-8 JSON up to 8 MiB. The tool looks at `id`, `verbs`, `addresses`, `public_nouns` and `items`. Each item needs a stable `id` and a display `label`. Add optional aliases to `names`. Cases and answers are ignored. The report contains project vocabulary and IDs, so keep it private.

| Finding | What to do |
| --- | --- |
| `error` | Separate two actions that have the same spelling, separate an action from an actor address or object name, or remove reserved control characters. |
| `warning` | Words like “hold”, “take” and “left” can also mean a withdrawal, ordinary speech or a direction. Add negative examples for the other readings. |
| `info` | Check shared category names, Unicode variants and public names of unseen items. |

Expect 2 warnings and 12 notes from the sample. If two cups share “cup”, keep that useful category. Try “wrap the cup” and check that the actor asks which one. Next use a unique label, then remove that item or say “never mind” before confirmation. The old preview must have no effect. Finally try a genuine edit and undo in your exported build.

The console shows up to 40 entries. The output contains all findings and the input digest. Exit 0 means no blockers, 1 indicates errors or warnings with `--strict`, and 2 indicates invalid input or an I/O problem. Pick a fresh output path. This check catches known name collisions. It cannot measure understanding or replace a replay.
