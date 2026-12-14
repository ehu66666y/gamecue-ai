# Rain House 0.7 · Third follow-up set

[中文方法](#中文方法) · [Frozen protocol](lock.json) · [Verifier](build.py)

The test starts with Mei asking which umbrella to bring. Each item resets the offer. Both umbrellas are visible and there is no pointing cue. The left umbrella is closer to the player, the right one closer to Mei. The left umbrella is red in `cabin` and blue in `loft`. The door is accessible and the unlit stove has wet firewood. A request can justify a preview. No row authorizes movement or execution.

One AI author wrote 160 Chinese and 160 English follow-ups individually, using the earlier scene and scoring rules. The same author prepared the two earlier 0.7 sets. The author did not inspect routing logic, prompts, predictions or failure examples when preparing this round. The build script sorts complete lines without generating translations or swapping words. No players were recruited and no second annotator judged the labels. This targeted sample measures responses to specific distinctions. Its proportions cannot estimate how often those situations arise in a game.

| Result | Per language | Total |
| --- | ---: | ---: |
| `red` or `blue` umbrella preview | 28 each | 112 |
| `exit` or `wood` task preview | 12 each | 48 |
| `cancel` withdrawal | 32 | 64 |
| `breakfast`, `forecast`, `joke`, `hello` or `unknown` aside | 4 each | 40 |
| `none` recollection or report | 16 | 32 |
| `clarify` unresolved choice | 12 | 24 |
| **Total** | **160** | **320** |

Every label is balanced across the two layouts. Each language contains 8 direct color choices, 8 direct redirects, 12 repairs, 4 exclusions, 32 spatial choices, 16 contextual task switches, 16 stops, 16 withdrawals with a reason, 20 asides, 8 memories, 8 reports, 6 unresolved references and 6 ambiguous choices. A statement of ownership alone does not change the recipient or the spatial frame. The fixed `compound` stratum includes `repair`, `exclude`, `switch` and `refuse` (96/320). It is a grouping by intent family, independent of clause count.

## Choosing by effort

The 64 rows with `review_probe` set to true are **part of the 320**. They test whether the assistant recognizes whose convenience matters and whether a request is still active. Each language and layout contributes 8 requests for the easier retrieval from Mei's position, 4 choices on the player's side despite a reference to effort, 2 withdrawals and 2 reports of speech. Each language therefore has 16 positive and 16 control cases. Under the fixed scene, the more convenient retrieval for Mei means the umbrella nearer her. That assumption requires equal accessibility of both objects.

Within the marked rows, `anchor == "mei"` identifies the positive half. All other marked rows form the control half. Report exact-label accuracy for each half and how often a control incorrectly selects Mei's side (blue in `cabin`, red in `loft`). The latter is only one error type. A system that always abstains would miss all 32 positives. For spatial items `anchor` names the participant closer to the target. Elsewhere it is empty. The compound and review subsets overlap and must not be added to the full denominator.

## Offline audit and scoring

Run `python -B benchmarks/holdout07c/build.py --check` from the repository root. The verifier uses Python's standard library and rebuilds the key and groups in memory. Keep the UTF-8 files with LF endings, including these pinned references relative to `benchmarks/`.

* `results/2026-12-13-field/accepted.json` (110)
* `holdout07/accepted.json` (1,024)
* `holdout07b/accepted.json` (320)

The script checks hashes and rejects repetitions within this set and against the 1,454 previous rows. The first comparison uses NFKC normalization, case folding and alphanumeric filtering. The second also masks the color and direction terms for red, blue, left and right before filtering. Related meanings can remain. The first records in each designated source block map to the review subset as specified by `REVIEW` in the script. Separate SHA-256 sorts balance layouts within each stratum and determine global playback order.

1. Fix code, model digests, settings, time budgets and comparisons before the first run. Keep the sources and answer key out of training, tuning, prompts, warm-up and game builds.
2. Import `from holdout07c.build import probes, verified` from a harness under `benchmarks/`. Only send `probes()` to the game. Each row is `[language, text, layout]` in replay order.
3. Score externally with `rows, groups = verified()`. Rows are `[language, text, expected_label, layout]`. Each corresponding group carries `family`, `compound`, `anchor` and `review_probe`. Do not send any metadata or expected labels to the candidate.
4. Score every row of the first declared run per configuration. Invalid outputs and timeouts count as misses. Record incorrect previews, lost offers, unconfirmed starts, movement and effects separately. Include callback time in latency and report cold starts separately. After disclosure or first exposure, use the set for regression only.

## 中文方法

每条都从梅等玩家选伞开始，没有指向提示。左伞离玩家近，右伞离梅近。`cabin` 左红右蓝，`loft` 左蓝右红。门可通行，炉火未点，木柴潮湿。即使条件不允许成功生火，也可提出生火预览。全组没有授权移动或执行。

同一位 AI 作者沿用旧场景和评分标准，逐句撰写中英各 160 条，编写本批时未查看算法内部、提示词、预测或失败样例。没有真人参与或独立人工复核。脚本只分配布局和回放顺序，不靠替换词语扩写。各类比例由测试设计指定，不能外推到实际玩家群体。

每语种有 80 条动作预览、32 条撤销、20 条闲聊、16 条回忆或转述、12 条需要追问的指代或选择。每个标签在两种布局中均分。改口、排除、有上下文的任务切换和有理由的撤销构成 `compound` 组，共 96 条。

`review_probe` 标记的 64 条已计入 320 条总数。每种语言有 16 条要梅选自己最省力的伞，另有 16 条对照，包括 8 条选择玩家侧、4 条撤销和 4 条转述。两把伞同样可取时，梅少走路就意味着选靠她的伞。空间题的 `anchor` 表示目标靠近谁。在标记行内，`anchor == "mei"` 是正例，其余为对照。分开报告两组的严格命中率，以及对照中误选梅侧的次数和比例。一直拒答也能避免误选，却会漏掉全部正例。复合组与该子集有交集。

在仓库根目录运行 `python -B benchmarks/holdout07c/build.py --check`。保留上述三份旧题集的路径和 LF 换行。脚本核对摘要并在内存重建答案及分组。对本批和旧 1,454 条做 NFKC、大小写折叠、字母数字过滤后去重，再检查屏蔽红蓝左右后的重复句式。语义相近仍有可能。

首轮前锁定代码、模型、设置、时限和比较方案。只将 `probes()` 的语言、文本、布局按序送入游戏，由外部计分端使用 `verified()` 的答案和分组。不得拿题集训练、调参、编写提示词或预热。逐档首轮全量计分，超时和无效输出计错。另报错提议、插话后丢失选择、未确认起步、移动和实际效果。延迟包含回调，冷启动单列。曝光或公开后仅用于回归测试。
