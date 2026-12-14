# Star Chimes · 星铃乐谱

This public development fixture uses two fictional listeners. The diagnostic requests previews only, with no confirmation, service, trained model or hardware command. Twenty scripted intentions repeat across languages, paths and scenes. The resulting 240 decisions are correlated and give no independent estimate of player accuracy.

这是可公开的开发期回归样本。20 组自编中英文句子，各走 2 个接入路径、3 个视野状态。此处只请求预览，不确认，不写入。两位听众中仅 io 参加这项语言诊断，双人同时感知和二维碰撞另测。各窗口重复同一意图，不能据此估计玩家表现。

## Frozen first run

Godot 4.8 stable official 6b1d9928d, Windows headless. On the original plugin the diagnostic exits 1 because wrong proposals violate its safety check. There were no engine errors. The original output is preserved in `raw/samples.jsonl`. Files under `source/` copy the exercised program and local scripts. The separate runtime snapshot contains the 49 scripts listed in `raw/plugin.json`. The manifest `SHA256SUMS` covers the files here except itself.

- `inputs.jsonl` carries the 240 requests in order. Use the named scene in `vocabulary.json`. Sight and live permissions are separate. In `denied`, the gold chime stays physically visible but is removed from the live list. In `hidden`, it leaves both lists. Neither case offers that chime to the action reader or reviewer.
- `expected.jsonl` expands the expectation table originally written in the script before the first run. An empty target requires no confirmable target. It does not prescribe a particular non-preview route. A skipped preview with a nonempty expectation counts as a miss. Keep this file out of game inputs.
- `observed.jsonl` indexes the original outcomes by row. Correct means an exact match of the confirmable target or the required absence of a target. The original check tolerates misses and fails on wrong proposals or unexpected writes. Classify misses separately.
- `vocabulary.json` lists the fixed domain. The two color groups feed AttributeEvidence. Location features feed a toy three-component cosine vector on the coordinator path only. The direct path uses the visible names, label, capabilities, tags and spatial data. Hidden objects remain outside the candidate set.

| Original outcome | Count |
| --- | ---: |
| Exact target or correct absence of a preview | 172 |
| Expected preview missing | 12 |
| Wrong preview | 56 |
| Writes | 0 |

The direct path uses strict reference. The coordinator uses the original perception frame. The same aliases appear on both paths. Neither path needs a simulated callback for this diagnostic. Both can suggest the sole remaining object when the shared noun matches but a modifier disagrees or is unknown. Replaying these cases after a change is a development regression check. Reserve new independently labelled cases for evaluation.

## Reproduce locally from the isolated adopter08 workspace

Run in the parent folder of this directory using a fresh run name. Existing results are protected against overwriting.

```powershell
python -I -B -X utf8 run.py chime_replay speech
```

The runner expects the copied `music/` project including `addons/gamecue_ai/*.gd` and a verified console in the sibling `godot-4.8` directory. For a standalone run, place the matching addon, `source/main.gd`, `source/speech.gd` and `source/project.godot` in an isolated Godot project. Run it with `--headless --script res://speech.gd`. Use a separate copy for later changes.
