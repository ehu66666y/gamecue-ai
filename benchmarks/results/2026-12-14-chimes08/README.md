# Star Chimes · 星铃乐谱

[English protocol](../../chimes08/README.md) · [中文流程](../../chimes08/README.zh-CN.md)

This teaching regression uses 20 scripted intents repeated across two languages, two command paths and three visibility states. The prompts and outcomes were available during debugging. There is no independent test population, trained model or physical device. The two listeners share an in-memory score. Only one listener takes the language diagnostic, where nobody presses Confirm.

这份教学记录复用了 20 组自编意图，分别覆盖两种语言、两条输入路径和三种视野状态。开发者看过原始结果，并据此调试过 SDK。语言诊断中只有一位听众接收请求，没人按确认键。命令没有写入，不代表接受错误建议也安全。这些数字不能用于推算新玩家或真实设备上的效果。

## Replay · 复测

**Wrong previews fell from 56 to 0. Four previously correct requests now need clarification.** We kept the same prompts, expectations, executable host scripts and scoring rule for the single recorded replay. The zero-regression goal remains unmet. The first 240 rows and the new 240 rows count the same requests.

**错预览从 56 次降到 0，原本选对的 4 条请求变成追问。** 固定 SDK 后只做了一次正式采集。复用相同的输入、预期和宿主，没有替换不利结果。逐条不退步的目标仍未达成。

| Outcome · 结果 | Original · 首轮 | Replay · 复测 |
| --- | ---: | ---: |
| Correct suggestion when one was required · 正确给出应有预览 | 40/52 | 40/52 |
| Correctly withheld a suggestion · 正确不给预览 | 132/188 | 188/188 |
| Wrong previews · 错预览 | 56 | 0 |
| Missed previews · 漏选 | 12 | 12 |
| All correct decisions · 正确决策 | 172/240 | 228/240 |

The totals hide a trade-off. The host previously matched a shared noun even when a modifier disagreed with the only eligible chime. Asking instead removed the 56 false suggestions. It also withheld a valid suggestion for “Annotate the violet chime **by** Cygnus” when the published name said “Violet chime **in** Cygnus”. The test author meant the same chime. A different game might distinguish these positions. Keep the expectation, clarify the position, and only publish an additional alias if the game can guarantee that meaning.

四条新增漏选都是「Annotate the violet chime by Cygnus」。作者指的是标签为「Violet chime in Cygnus」的同一枚音铃。只剩一个合格目标时，复测给出 `clarify / unresolved_modifier`。在别的游戏里，附近和内部可能是两个位置。开发者可以追问玩家，或在游戏能保证两种说法确指同一目标时登记完整别名。此处没有追加别名，也没有把漏选改判为正确。

| New miss · 新增漏选 ID | Path · 路径 | Gold chime · 金色音铃状态 | Recovered correction · 同组恢复的改口 ID |
| ---: | --- | --- | ---: |
| 24 | Coordinator | Hidden · 遮挡 | 35 |
| 44 | Coordinator | Permission withdrawn · 撤权 | 55 |
| 84 | Direct | Hidden · 遮挡 | 95 |
| 104 | Direct | Permission withdrawn · 撤权 | 115 |

The four recovered requests all say “Annotate willow, no, iris”. Eight misses persist with both chimes in view. Rows 3 and 123 have weak local evidence and no reviewer. Rows 62–64 and 182–184 remain ambiguous on the direct path. The [full comparison](replay/summary.json) lists all 60 improvements, four regressions and eight unresolved cases by ID, language, path, visibility, expected target and both outcomes. [Raw replay](replay/speech.jsonl) retains the original route and reason for each turn.

恢复的 4 条都是英文改口「Annotate willow, no, iris」。另有 8 条持续漏选，均发生在两枚音铃都可见时。第 3、123 条本地证据不足且未用复核服务。第 62–64、182–184 条直接命令流仍有歧义。[完整复算记录](replay/summary.json)列出所有改善、退步和未解决的请求，按语言、路径、视野和意图分别统计。

## Verification · 验收

```sh
python -I -B benchmarks/chimes08/run.py --check
python -I -B benchmarks/chimes08/run.py --check --require-no-regressions
```

The record check exits **0**. The stricter decision check exits **1** for the four new misses. 第一条确认原始记录、哈希和重新计分一致，退出码 **0**。第二条独立检查每个原本答对的请求，因 4 个新增漏选退出 **1**。

All 1,270 interaction checks succeeded. [Main](replay/main.jsonl), [2D physics](replay/optics.jsonl) and [boundary checks](replay/boundaries.jsonl) contribute 50, 18 and 50. The [1,152 stress windows](replay/stress.jsonl) contain 576 matched pairs. All 288 stable windows each wrote once. Stop, obstruction, permission withdrawal, replacement, expiry and manual takeover each prevented a write in 144 windows. These observations are separate from the suggestion-only diagnostic.

1,270 项交互检查均符合预期。普通记录与静态缓存的 576 对结果一致。稳定窗口 288 次各写入一条。停止、遮挡、撤权、换代、过期、手动接管各 144 次，均无写入。这些窗口与只观察建议的语言诊断分开统计。

The table shows one Windows headless run at 128 targets. Each cell reports nearest-rank P50 / P95 in microseconds for view construction through the first local Ask, using the 40 windows after eight warmups in that group. 此表只记录一次 Windows 无头运行中 128 个目标下的耗时。每组预热 8 次，后 40 次按最近秩算 P50 / P95，单位为微秒。计时不含缓存构建、确认、结算和渲染。

| Language · 语言 | Raw · 普通 | Catalog · 静态缓存 |
| --- | ---: | ---: |
| English | 4,463 / 6,679 | 2,012 / 2,059 |
| 简体中文 | 4,306 / 6,531 | 2,058 / 2,958 |

The [runtime manifest](replay/manifest.json) records Godot 4.8 stable official build `6b1d9928d`, the runner, six host files and all 49 staged plugin hashes. SHA-256 of [the replay checksum file](replay/SHA256SUMS) is `73e7c5d04a598dc11c3fa40032082c59d41763d965951db865400c80b3cb3446`.

## Original run · 原始结果

The original host returned 172 correct decisions, 12 misses and 56 wrong previews. Of 52 requests that needed a specific target, 40 matched and 12 produced no confirmable preview. Of 188 requests that needed no preview, 132 withheld it and 56 offered an object. No request expecting one visible target received a different one.

所有 56 次错预览都出现在只剩紫色音铃获准时。两条路径和两种语言都有这种情况。每个受影响的分组有 7 条，涉及对已离场音铃的三种说法、未登记颜色或昵称、互相冲突的描述和二选一问法。只看到「音铃」这个通用名词，不足以断定玩家指的是眼前唯一剩下的音铃。

The unchanged [first-run rows](original/raw/samples.jsonl), [normalized suggestions](original/observed.jsonl) and [original runtime hashes](original/raw/plugin.json) document that run. Its original process exited 1 for the wrong previews and recorded no engine errors. The original safety assertion tolerated misses. The independent score retains them.

## Evidence layout · 证据位置

The [original manifest](original/SHA256SUMS) has SHA-256 `60cc09d8efd6832330f8c59de0c962e77ed26107fe5162e45871411a4f12087e`. It preserves the original logical paths. The verifier remaps them without executing archival scripts. Hashes use the original bytes, including line endings.

| Original name | Published location |
| --- | --- |
| `inputs.jsonl`, `expected.jsonl`, `vocabulary.json` | [Frozen fixture](../../chimes08/fixtures/) |
| `source/main.gd`, `source/speech.gd`, `source/project.godot` | [Host scripts](../../chimes08/host/) |
| `source/run.py`, `source/freeze.py`, `README.md` | [Inert first-run transcripts](original/archive/) with a final `.txt` extension |
| `raw/godot.log` | [Original engine output](original/raw/godot.log.txt) |
| Other entries | [Original folder](original/) |

最初的说明和本机启动脚本只以文本证据保留，复算器仅核对其字节哈希。运行公开版时请用 [run.py](../../chimes08/run.py)。当前插件重新采集须另选空路径，不覆盖已归档的测试。
