# A cabinet, its owner and its latch

[简体中文](README.zh-CN.md) · [Developer kit](../README.md) · [Test data](catalog.json) · [Conversation tests](../TURNS.md)

“Photograph the amber cabinet” and “Photograph the amber cabinet’s owner” share a name. Picking the first name match could photograph the wrong subject. The host must assign three independent targets and supply the complete expressions used for each.

| Host ID | Visible name | Allowed operation |
| --- | --- | --- |
| `case` | amber cabinet | photograph, lock or examine |
| `guide` | amber cabinet's owner | photograph |
| `bolt` | amber cabinet's latch | lock |

Only list perceived, live objects under `items`. Include complete, safe-to-disclose names in `public_nouns` even when a known subordinate target disappears. The vocabulary carries no authority. Never expose hidden locations or secret relationships through it. Recheck identity, generation, visibility and the allowed action at confirmation. On disappearance, invalidate the old preview. Never transfer its permission to the remaining object.

## Run it on the kit you plan to ship

From the kit directory run `python parts/check.py --out parts-result.json`. The script needs Python 3.11+ and .NET 10. To include Godot and the C# path on Unity's bundled Mono, add `--engine "<Godot console>" --editor "<Unity.exe>"`. The Mono probe does not exercise Editor Play Mode. Use a new output name on each run.

The 94 bilingual examples cover six snapshots, including an absent owner, reordered items and a disabled operation. Each is repeated with reversed item order. Six simulated host schedules check ordinary confirmation, revocation, replacement and a lost acknowledgement. The 188 checks per schedule share inputs. Count them once when estimating coverage. No actual camera, lock or save is touched.

## Bring a scene

Copy [catalog.json](catalog.json), keep the original kit intact and pass `--data my-scenes.json`. Each case is an array of eight strings in this order.

```json
["cabinet_present", "en", "Photograph the amber cabinet's owner.", "", "", "preview", "photograph", "guide"]
```

The fields are snapshot, language, line, offered operation, empty prior, expected result, operation and target. Use `hold` to accept either a clarification or no action. Use `none`, `clarify` or `cancel` for exact checks. Only `preview` can have a nonempty operation and target. The report lists failed row numbers starting at zero. Subtract the original case count to find a mirrored row. A disagreement, order change, permission violation or wrong preview fails the run.

This test measures a deliberately small, known vocabulary. An unseen part name can still be mistaken for the main object. Add realistic negative cases from your own scene and test the disappearing target before enabling confirmation.
