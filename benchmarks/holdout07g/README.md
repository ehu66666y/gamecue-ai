# Rain House 0.7 · Seventh follow-up set

[中文说明](#中文说明) · [Verifier](build.py) · [File digests](lock.json)

## Starting state

Reset before every reply. Mei has just offered to fetch an umbrella. Both people can see both umbrellas, and neither is pointing. The left umbrella is closer to the player. The right one is closer to Mei. Distance is the only difference in effort. The door is accessible. The stove is cold and the wood is damp.

| Layout | Left, near the player | Right, near Mei |
| --- | --- | --- |
| `cabin` | Red | Blue |
| `loft` | Blue | Red |

An action label describes a possible preview. No reply here authorizes moving or carrying out an action. The door request is a visit to the door. Opening or unlocking it is outside the task. Starting a fire is eligible for a preview even with damp wood.

## Origin and limits

One independent AI author wrote and labelled 160 Chinese and 160 English replies in separate passes. The brief, the 07f instructions and its verifier specified the scene, distinctions, quotas and format. The author knew these targets while writing. There was no human play session or second annotator. This deliberately balanced sample gives no estimate of real player frequencies.

The author did not inspect previous utterances, game code, predictions or scores. Local scripts used older inputs for integrity checks and duplicate detection, returning counts, hashes and the positions of collisions in the **new** source. New lines that collided were rewritten before sealing. Similar meanings can still recur. Keep the first replay separate from subsequent regression runs.

## Labels and strata

| Expected label | Per language per layout | Total |
| --- | ---: | ---: |
| `red`, `blue` | 14 each | 112 |
| `exit`, `wood` | 6 each | 48 |
| `cancel` | 16 | 64 |
| `breakfast`, `forecast`, `joke`, `hello`, `unknown` | 2 each | 40 |
| `none` | 8 | 32 |
| `clarify` | 6 | 24 |

Within each language the 160 replies include 8 direct colour choices, 8 direct requests for another task, 12 corrections, 4 exclusions, 32 spatial choices, 16 changes of task in context, 16 stops, 16 withdrawals with reasons, 20 asides, 8 memories, 8 reports, 6 unresolved references and 6 underspecified choices.

The final explicit choice governs a correction. Excluding one umbrella can identify the other. Ownership alone establishes neither location nor a change of recipient. Recollections and reports give no present instruction. Clarify a choice when the necessary fact is missing. The 96 rows marked `compound` are the `repair`, `exclude`, `switch` and `refuse` families. The tag follows meaning, regardless of sentence count.

## Review subset

In each language and layout there are 8 requests to minimize Mei's effort, 4 choices on the player's side that also mention effort, 2 withdrawals and 2 reports. These 64 rows are part of the full set. Some also count as compound. The verifier flags the first records in designated source blocks using `REVIEW`, splits the resulting strata evenly between layouts and independently orders the replays. Both orderings use SHA-256.

For a spatial choice, `anchor` names the person nearer the requested umbrella. Other families have an empty anchor. Among rows with `review_probe` set, report exact-label accuracy for the 32 positives (`anchor == "mei"`) and 32 controls separately. Also report how often the controls incorrectly select Mei's side, both count and fraction. That side is blue in `cabin` and red in `loft`. Abstaining on all rows misses every positive.

## Verification

Use UTF-8 with LF line endings. From the repository root, run the standard-library verifier.

```text
python -B benchmarks/holdout07g/build.py --check
python -B benchmarks/holdout07g/build.py --check --screen-current
```

The first command checks the seal, rebuilds the answers and groups in memory, checks counts and order, and compares every reply against the rest of this set and 3,086 pinned earlier inputs under `benchmarks/`.

| Input | Rows |
| --- | ---: |
| `results/2026-12-13-field/accepted.json` | 110 |
| `holdout07/accepted.json` | 1,024 |
| `holdout07b` through `holdout07f`, each `accepted.json` | 320 each |
| `interrupt07/cases.json`, `interrupt07b/cases.json` | 176 each |

The second command also screens against the current fitting tables and scene tests. At sealing this covered 4,316 scene rows, 588 turn-role rows, 2,630 distinct generated negatives, 23 `OTHER` entries and 23 `EXPECTED` keys. The verifier reconstructs the negative combinations from literals without running the test file. The `screened` section of the lock records counts and digests for these five evolving files. The optional check reports if that snapshot has changed.

Both checks hash alphanumeric text after NFKC normalization and case folding. A second pass substitutes one common marker for red, blue, left and right in both languages before filtering. Source replies are never printed.

## Replay

1. Before scoring, freeze code, model digests, settings, time limits and the comparisons to report. Exclude all panel files from training, tuning, prompt work, warm-up and game builds.
2. In a harness under `benchmarks/`, use `from holdout07g.build import probes, verified`. Only send `probes()` to the game. Each row contains `[language, text, layout]`.
3. Keep the key and metadata on the scoring host. `rows, groups = verified()` gives `[language, text, expected_label, layout]` and aligned `family`, `compound`, `anchor` and `review_probe` tags.
4. Score the first declared full run per configuration. A timeout or invalid output is a miss. Separately report incorrect previews, lost offers after asides, unconfirmed starts, movement and effects. Include callbacks in latency and separate cold starts. Once exposed, reserve the set for regression.

## 中文说明

每条回复前都重置到梅刚提出帮忙取伞的时刻。两人能看到两把伞，谁都没有指向其中一把。左伞靠玩家，右伞靠梅，取用难度只差距离。`cabin` 左红右蓝，`loft` 左蓝右红。门可以到达，去门边不包含开门或解锁。炉子是冷的，柴有些湿，生火仍可预览。所有回复均未授权移动或执行动作。

一位独立 AI 作者根据任务说明、07f 的场景说明和校验脚本，分别创作并标注中英文各 160 条。作者事先知道测试目标和配额，未查看旧题文本、游戏代码、预测或分数。脚本只为文件核验和查重读取旧语料，返回统计、摘要和新题中的碰撞位置，封存前已改写碰撞行。没有真人玩家参与，也没有第二位标注者。分层样本不能推断真实玩家的发言频率。

每种语言每个布局各 80 条。红伞和蓝伞各 14 条，去门边和生火各 6 条，取消 16 条，早餐、天气预报、笑话、问候、其他问题各 2 条，回忆和转述共 8 条，需要追问的有 6 条。改口以最后明确选择为准。排除一把伞后可选另一把。单凭归属无法确定位置，也不会改变接收者。回忆和转述没有当前指令。缺少必要信息时需要追问。

每种语言包括直接选颜色 8 条、直接请求其他任务 8 条、改口 12 条、排除 4 条、空间选择 32 条、结合上下文切换任务 16 条、直接叫停 16 条、说明理由后撤销 16 条、闲聊 20 条、回忆和转述各 8 条、指代不明和选择条件不足各 6 条。改口、排除、任务切换和附理由的撤销按语义标成 `compound`，合计 96 条。

复核组 `review_probe` 共 64 条，均包含在 320 条内，部分也属于复合组。每种语言每个布局各有 8 条要求梅省力的正例、4 条提及省力却选玩家侧的对照、2 条撤销和 2 条转述。空间选择的 `anchor` 指离目标伞更近的人，其他类别留空。在复核组内，`anchor == "mei"` 的 32 条正例和其余 32 条对照分别统计严格命中率。对照误选梅侧的次数与比例单列，梅侧在 `cabin` 是蓝伞，在 `loft` 是红伞。全部拒答会漏掉所有正例。

在仓库根目录执行上方校验命令。常规校验核对文件摘要，在内存中重建答案与分组，检查题内重复并与九份固定旧题共 3,086 条比对。加 `--screen-current` 还会比对当前训练表和场景测试，封存时这五个文件共提供 7,580 条输入，摘要记录在锁文件的 `screened` 字段中。先做 NFKC 归一化、大小写折叠和字母数字过滤，再以 SHA-256 比对。另一路在过滤前把中英文的红、蓝、左、右替换成同一标记。两轮查重仍可能留下语义相近的说法。按 `REVIEW` 指定各区块开头的记录，分层排序后均分布局，再独立排序确定回放顺序。

测试前锁定代码、模型摘要、设置、时限和比较方式。所有题集文件均不得用于训练、调参、编写提示词、预热或游戏打包。游戏只接收 `probes()` 的语言、文本和布局，外部计分端用 `verified()` 取得答案和分组。每档以事先声明的首轮全量结果计分，超时和无效输出计错。另报误提议、插话后丢失选择、未确认便起步、移动和实际效果。延迟计入回调耗时，冷启动单列。题集曝光后仅用于回归。
