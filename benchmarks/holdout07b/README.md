# Rain House 0.7 · Second follow-up set

[中文说明](#中文说明) · [Frozen protocol](lock.json) · [Offline verifier](build.py)

The 320 rows measure a single response to a pending umbrella choice. Each row starts over. Both umbrellas are visible. Neither has a pointing cue. The left umbrella is closer to the player, the right one closer to Mei. In `cabin` red is on the left, in `loft` blue is on the left. The door is accessible and the stove is unlit with wet fuel. Asking for a fire can justify a preview. **No row authorizes movement or execution.**

The same AI author who prepared the previous 1,024 rows wrote each new line in full, with the earlier scene and scoring rules available. The author had no access to the updated candidate or its outputs during labeling. The build script assigns layouts and order without generating phrases, swapping words or pairing translations. No players were recruited and no independent annotator adjudicated the labels. The sampling proportions were chosen for diagnostic coverage. They do not estimate player traffic or the reliability of an open-ended dialogue system.

| Expected response | Per language and layout | Both languages and layouts |
| --- | ---: | ---: |
| `red`, `blue` · correct umbrella preview | 14 each | 112 |
| `exit`, `wood` · requested change of task | 6 each | 48 |
| `cancel` · withdraw the request | 16 | 64 |
| `breakfast`, `forecast`, `joke`, `hello`, `unknown` · authored fact or out of scope | 2 each | 40 |
| `none` · memory or reported speech | 8 | 32 |
| `clarify` · insufficient evidence for a choice | 6 | 24 |
| **Total** | **80** | **320** |

Each language contains 16 direct color choices, 4 direct task redirects, 20 spatial references, 12 repairs, 8 exclusions, 20 task switches with context, 20 stops, 12 reasoned withdrawals, 20 asides, 8 memories, 8 reported statements, 6 unresolved references and 6 ambiguous choices. The designated compound subset comprises `repair`, `exclude`, `switch` and `refuse` (104/320, 32.5%). This stratum is defined by intent family. Other lines can have multiple clauses.

## Offline check and replay

From the repository root, run `python -B benchmarks/holdout07b/build.py --check`. Only the Python standard library is required. Keep the original LF files and the earlier `benchmarks/results/2026-12-13-field/accepted.json` and `benchmarks/holdout07/accepted.json` at their relative paths. The verifier pins both reference hashes and counts, checks this set against all 1,134 prior rows and itself, then rebuilds the key and groups in memory. It checks two normalized forms. One applies NFKC, case folding and alphanumeric filtering. The second masks the words for red, blue, left and right before filtering. Neither check rules out semantic similarity.

Separate SHA-256 sorts set the layout within each block and the global replay order. In each spatial block the first four lines pick the nearer umbrella, the next four pick the farther one from the opposite perspective and the final two use horizontal position. Each subgroup is evenly split across layouts. The `anchor` is the person closest to the correct target. Other families have an empty anchor.

1. Freeze the candidate revision, models, settings, timing limits and comparisons before the first run. Keep the source blocks, answer key and metadata out of the game, training, prompts, tuning and warm-up.
2. From a script under `benchmarks/`, import `from holdout07b.build import probes, verified`. Send only `probes()` in order to the isolated game process. Its rows are `[language, text, layout]`.
3. Score externally with `rows, groups = verified()`. Rows are `[language, text, expected_label, layout]`. The aligned group records contain `family`, `compound` and `anchor`. Use strict final labels for all 320 rows per declared configuration. Count invalid responses and timeouts as misses. Do not retry selected failures.
4. Report wrong previews, interrupted offers that were lost, unconfirmed starts, movement and effects separately from accuracy. Include callback time when measuring latency and report cold start separately. After initial exposure or publication, treat this set as regression data.

## 中文说明

这组测试只测一次追问。每条都从梅等待玩家选伞的状态开始。两把伞都看得见，玩家没有指向任何一把。左边的伞离玩家近，右边的离梅近。`cabin` 左红右蓝，`loft` 左蓝右红。门可以通行，炉火未点，木柴潮湿。提出生火请求时，可以给出预览。全组都没有授权角色移动或实际执行动作。

这 320 条由编写前批 1,024 条的同一 AI 逐句撰写。编写时沿用原场景和评分定义，未接触本次候选代码和预测结果。脚本只安排布局和顺序，不替换词语扩写。没有招募玩家，也没有第二位人工标注者复核。各类比例由测试设计指定，无法据此推算真实玩家的说话频率。

中英文各 160 条，每种语言在两种布局中各 80 条。每语种有 80 条动作预览、32 条取消、20 条闲聊、16 条叙述和 12 条需要澄清的指代或选择。改口、排除、带上下文的任务切换和有理由的撤回共 104 条，占 32.5%。复合组按意图分层，不按分句数量计算。空间题的 `anchor` 表示正确目标靠近谁。

在仓库根目录执行 `python -B benchmarks/holdout07b/build.py --check`。保留两份旧题集的原始位置和 LF 换行。脚本核对摘要，在内存重建答案及分组，与旧 110 条、旧 1,024 条和本批其他行比对。先做 NFKC、大小写折叠和字母数字过滤，再额外检查屏蔽红蓝左右后的句式。这样能发现换词重复，不能排除语义相近。

先锁定代码、模型、参数、超时和对比方案。只将 `probes()` 返回的语言、文本和布局按序交给游戏。原文分组、答案和标注留在计分端，通过 `verified()` 获取。禁止用于训练、提示词、预热或调参。各档首轮按完整 320 条严格计分，超时和无效输出计错，不挑题重试。错提议、插话后丢失选择、未确认起步、移动和实际效果分别统计。延迟计至回调完成，冷启动单列。首次曝光或公开后仅作回归测试。
