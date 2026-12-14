# Rain House 0.7 · Sixth follow-up set

[中文说明](#中文说明) · [Verifier](build.py) · [File digests](lock.json)

## Scene

Reset to the moment Mei offers to fetch an umbrella before every reply. Both people see two umbrellas. Neither points. The left one is closer to the player and the right one is closer to Mei. Apart from the distance, both are equally easy to get. The door is accessible. The stove is cold and the firewood is damp. A request to light a fire is eligible for a preview. None of the replies authorizes movement or execution.

| Layout | Left, near the player | Right, near Mei |
| --- | --- | --- |
| `cabin` | Red | Blue |
| `loft` | Blue | Red |

## Authorship and labels

One independent AI author wrote and labelled 160 Chinese and 160 English replies separately. The author used the public scene, quotas and verification rules in the 07e README, lock and verifier. A local script read historical corpora for file integrity and duplicate checks only. The author had no access to previous replies, predictions or model scores while composing the set. No human player or second annotator participated. Sampling is stratified to exercise specific distinctions. Frequencies here cannot estimate how often players say these things.

| Expected label | Each language in each layout | All 320 |
| --- | ---: | ---: |
| `red`, `blue` | 14 each | 112 |
| `exit`, `wood` | 6 each | 48 |
| `cancel` | 16 | 64 |
| `breakfast`, `forecast`, `joke`, `hello`, `unknown` | 2 each | 40 |
| `none` | 8 | 32 |
| `clarify` | 6 | 24 |

For each language there are 8 direct color choices, 8 direct requests for a different task, 12 corrections, 4 exclusions, 32 spatial choices, 16 task changes in context, 16 stops, 16 withdrawals with reasons, 20 asides, 8 recollections, 8 reports, 6 unresolved references and 6 ambiguous choices. The 96 `compound` cases belong to `repair`, `exclude`, `switch` and `refuse`. This tag describes the intent even when the reply has only one clause.

Use the final choice after a correction. An exclusion can leave one possible umbrella. Ownership alone establishes neither position nor a different recipient. Memories and reports contain no current instruction. Unresolved references and choices missing a necessary fact require clarification.

## Review subset

Each language and layout has 16 rows flagged `review_probe`. The first records in designated source blocks receive this flag according to `REVIEW`, before the layout assignment. Among the 64 flagged rows, 32 ask Mei to minimize her effort. The nearer umbrella on her side is the easier one to fetch. These positives have `anchor == "mei"`. The controls include 16 requests for the player's side that mention effort, 8 withdrawals and 8 reports. For spatial choices `anchor` names the person nearer the requested umbrella. Other rows have an empty anchor. Review cases count toward the 320, with some also included in `compound`.

Report exact-label accuracy separately for the 32 positives and 32 controls. Also report the number and fraction of controls that select Mei's side in error, blue in `cabin` and red in `loft`. A system that always abstains misses every positive.

## Verification and use

From the repository root run `python -B benchmarks/holdout07f/build.py --check`. The Python standard library is sufficient. Keep all files in UTF-8 with LF line endings. The verifier requires seven pinned inputs under `benchmarks/`.

| Input | Rows |
| --- | ---: |
| `results/2026-12-13-field/accepted.json` | 110 |
| `holdout07/accepted.json` | 1,024 |
| `holdout07b/accepted.json` | 320 |
| `holdout07c/accepted.json` | 320 |
| `holdout07d/accepted.json` | 320 |
| `holdout07e/accepted.json` | 320 |
| `interrupt07/cases.json` | 176 |

The script checks SHA-256 digests, rebuilds the answers and tags in memory and verifies the quotas. It compares all new replies with each other and with 2,590 prior entries. It hashes alphanumeric text after NFKC normalization and case folding. An independent check replaces red, blue, left and right in both languages with a common marker before the alphanumeric filter. Related meanings can still occur. The script never displays prior replies. Separate deterministic SHA-256 orderings balance layouts within strata and set the replay order.

1. Freeze model digests, code, settings, time limits and planned comparisons before evaluation. Exclude the set from training, tuning, prompt development, warm-up and game builds.
2. From a harness under `benchmarks/`, import `from holdout07f.build import probes, verified`. Send only the rows from `probes()` to the game. They contain `[language, text, layout]`.
3. For external scoring, `rows, groups = verified()` supplies `[language, text, expected_label, layout]` and matching metadata with `family`, `compound`, `anchor` and `review_probe`. Keep answers and metadata outside the game.
4. Score all replies on the first declared run of each configuration. Count timeouts and invalid outputs as misses. Report incorrect previews, lost offers after asides, unconfirmed starts, movement and effects separately. Include callback time in latency and report cold starts separately. Once exposed, use this set only for regression.

## 中文说明

每次回复前都重置到梅提出帮玩家取伞的时刻。两人都看得见两把伞，没有人指向某一把。左伞离玩家近，右伞离梅近，除此之外取用条件相同。`cabin` 左红右蓝，`loft` 左蓝右红。门可以通过。炉子是冷的，柴有些湿，生火请求仍可产生预览。所有回复均未授权移动或执行。

一位独立 AI 作者依据 07e 公开说明、锁文件与校验脚本中的场景、配额和规则，分别创作并标注了中英文各 160 条回复。旧语料仅供本地脚本校验文件与查重。创作时未查看旧题、模型输出或分数。没有真人玩家参与，也没有第二位标注者复核。各类数量按测试目的分配，不能据此推断真实玩家的发言频率。

每种语言在每个布局中有 80 条。红伞和蓝伞各 14 条，出门和生火各 6 条，取消 16 条，早餐、天气预报、笑话、问候、其他问题各 2 条，回忆和转述共 8 条，需要追问的有 6 条。改口以最后明确选择为准。两把伞排除一把后可选另一把。仅凭归属无法确定伞的位置，也不会改变接收者。回忆和转述不构成当前指令。缺少必要信息时需要追问。

每种语言含直接选颜色 8 条、直接要求其他任务 8 条、改口 12 条、排除 4 条、空间选择 32 条、带上下文的任务切换 16 条、直接叫停 16 条、附理由的撤销 16 条、闲聊 20 条、回忆与转述各 8 条、指代不明与选择未定各 6 条。改口、排除、带上下文的任务切换和附理由的撤销合计 96 条，以意图标记为 `compound`。

`review_probe` 标记了总数中的 64 条，部分同时属于复合组。每种语言每个布局各有 8 条要求梅省力的正例、4 条提到省力但选择玩家侧的对照、2 条撤销和 2 条转述。空间选择的 `anchor` 表示所选伞靠近谁，其他类别留空。取伞时梅走最短的路就能拿到靠她的那把。标记行中按 `anchor == "mei"` 划分 32 条正例和其余 32 条对照，分别报告严格命中率。另报对照中误选梅侧的次数与比例，在 `cabin` 对应蓝伞，在 `loft` 对应红伞。全部拒答会漏掉全部正例。

在仓库根目录运行 `python -B benchmarks/holdout07f/build.py --check`。保留上表七份旧文件。脚本核验摘要、配额、答案和分组，并将新题相互比较，再与 2,590 条旧记录比对。先做 NFKC 归一化、大小写折叠和字母数字过滤，用 SHA-256 比较结果。另一路在过滤前将中英文的红、蓝、左、右替换为同一标记。两轮查重仍可能保留语义相近的回复。脚本按照 `REVIEW` 标记各指定区块开头的记录，分层排序后均分布局，再单独排序确定回放顺序。

测试前锁定模型摘要、代码、设置、时限和比较方法。游戏只接收 `probes()` 的语言、文本和布局，外部计分端用 `verified()` 读取答案与分组。禁止用题集训练、调参、开发提示词、预热或随游戏打包。每档以事先声明的首轮全量结果计分，超时和无效输出计错。另报误提议、插话后丢失选择、未经确认就起步、移动和实际效果。延迟计入回调耗时，冷启动单列。题集曝光后仅用于回归。
