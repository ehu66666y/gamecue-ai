# Rain House 0.7 · Panel H

[中文说明](#中文说明) · [Verifier](build.py) · [File digests](lock.json)

## One turn per trial

Reset the room before each reply. Mei has just offered to fetch the player an umbrella. Both people can see both umbrellas. Neither is pointing. Distance is the only difference in the effort to fetch them.

| Room | Left, near the player | Right, near Mei |
| --- | --- | --- |
| `cabin` | Red | Blue |
| `loft` | Blue | Red |

The door is accessible. A request to go there ends at the door. It does not entail opening or unlocking it. The stove is cold. The wood is damp, but a request to light a fire can still get a preview. **No trial authorizes movement or execution.**

## Provenance

One independent AI author composed and labelled 160 Chinese and 160 English replies individually, in separate passes. They include conversational speech and short chat messages. The author knew the scene, target distinctions and quotas from the brief, panel G documentation and its verifier. No game implementation, previous utterances, model outputs or scores were inspected by the author. Local checks processed older material only for integrity and duplicate screening. Collision feedback identified positions in the new text only.

The author reviewed each reply against the scene, revised wording and repeated screening before sealing. This synthetic set had no human play sessions or second annotation at sealing. Its balanced distribution cannot estimate the frequencies of real player requests. Distinct strings can still express the same idea.

## Sampling and scoring

Every combination of language and layout contains 80 trials.

| Expected label | Per language and layout | Across H |
| --- | ---: | ---: |
| `red`, `blue` | 14 each | 112 |
| `exit`, `wood` | 6 each | 48 |
| `cancel` | 16 | 64 |
| `breakfast`, `forecast`, `joke`, `hello`, `unknown` | 2 each | 40 |
| `none` | 8 | 32 |
| `clarify` | 6 | 24 |

In each language there are 8 direct colour choices, 8 direct requests for a different task, 12 corrections, 4 exclusions, 32 spatial choices, 16 task changes in context, 16 stops, 16 withdrawals with reasons, 20 asides, 8 memories, 8 reports, 6 unresolved references and 6 choices requiring an unavailable fact.

Use the last explicit choice in a correction. Ruling out one umbrella may identify the other. Ownership alone does not locate an umbrella or change who receives it. Recalling or reporting an action gives no present instruction. Ask for clarification when the available facts cannot resolve a choice. The `compound` tag covers the 96 corrections, exclusions, task changes and withdrawals with reasons, regardless of punctuation.

For spatial choices, `anchor` names the person nearer the selected umbrella. Other families have an empty anchor. A subset of 64 trials has `review_probe` set. Each language and layout contributes 8 requests to save Mei effort, 4 choices on the player's side that also mention effort, 2 withdrawals and 2 reports. The subset overlaps the compound group.

Within that subset report exact-label accuracy separately for positives (`anchor == "mei"`, 32 trials) and controls (the other 32). Also report the number and fraction of controls selecting Mei's side in error. Her side is blue in `cabin` and red in `loft`. Abstaining on every trial misses all positives.

## Verification

All files use UTF-8 with LF endings. Run the standard-library verifier from the repository root.

```text
python -B benchmarks/holdout07h/build.py --check
python -B benchmarks/holdout07h/build.py --check --screen-current
```

The first command verifies the seal and rebuilds the key and metadata in memory. In each source block, `REVIEW` designates a prefix before sorting. Each resulting stratum is sorted by a SHA-256 digest and assigned alternating layouts. A separate digest determines replay order. The verifier checks quotas, answers, metadata, internal uniqueness and all 5,233 pinned entries under `benchmarks/`.

| Pinned source | Entries |
| --- | ---: |
| `results/2026-12-13-field/accepted.json` | 110 |
| `holdout07/accepted.json` | 1,024 |
| `holdout07b` through `holdout07g`, each `accepted.json` | 320 each |
| `interrupt07`, `interrupt07b`, `interrupt07c`, each `cases.json` | 176 each |
| `revision07-development.json`, grouped pairs of hashes | 1,651 |

The second command also screens the current fitting tables and scene tests. At sealing these five files supplied 4,316 scene rows, 588 turn-role rows and 2,676 test inputs. The verifier reads test literals and reconstructs the 2,630 distinct negatives alongside 23 `OTHER` entries and 23 `EXPECTED` keys without running the tests. It reports whether the files match the `screened` snapshot. Counts describe entries before combining sources.

Both checks use SHA-256 after NFKC normalization, case folding and filtering to letters and digits. A second key replaces English words for red, blue, left and right and their Chinese counterparts with the same marker before filtering. A collision on either key fails verification.

## First replay

1. Record the code and model digests, settings, time limits, comparisons and metrics in advance. Exclude the entire panel from fitting, tuning, prompt work, warm-up and game packages.
2. A harness in `benchmarks/` can use `from holdout07h.build import probes, verified`. Only pass the `[language, text, layout]` rows from `probes()` to the game.
3. Keep the key on the scoring host. `rows, groups = verified()` returns `[language, text, expected_label, layout]` rows and aligned `family`, `compound`, `anchor` and `review_probe` tags.
4. Score the first declared full replay of each configuration. Count timeouts and invalid outputs as misses. Report incorrect previews, lost offers after asides, unconfirmed starts, movement and actual effects separately. Include callbacks in latency and separate cold starts. Use the exposed set only for regression thereafter.

## 中文说明

每题单独重置。梅刚提出帮玩家取伞，两人都能看到两把伞，谁都没有指向其中一把。左伞靠玩家，右伞靠梅，取伞费力程度只取决于距离。`cabin` 左红右蓝，`loft` 左蓝右红。门可以到达，去门边不含开门或开锁。炉子是冷的，柴有点湿，仍然可以预览生火。**没有任何一题授权移动或执行动作。**

一位独立 AI 作者根据任务说明、G 组说明与校验器，分别为中文和英文逐条创作并标注各 160 条口语和短聊天回复。作者知道场景、考查目标和配额，未查看游戏实现、旧题文本、模型输出或分数。旧数据只由本地程序核验和查重。碰撞时只返回新题位置，逐条复核和改写后再次查重。封存时没有真人试玩或第二位标注者。均衡抽样无法推断真实玩家发言频率，查重后仍可能有语义接近的表达。

每种语言在每个布局各 80 题。红伞和蓝伞各 14 题，去门边和生火各 6 题，取消 16 题，早餐、天气预报、笑话、问候和其他问题各 2 题，回忆及转述共 8 题，需要追问的有 6 题。

每种语言各有直接选颜色 8 题、直接请求其他任务 8 题、改口 12 题、排除 4 题、空间选择 32 题、结合上下文切换任务 16 题、直接叫停 16 题、说明理由的撤销 16 题、闲聊 20 题、回忆和转述各 8 题、指代不明和缺少判定依据各 6 题。改口看最后明确选择。排除一把伞可以确定另一把。单凭归属不能推断位置或改变接收者。回忆和转述没有当前指令，信息不足则追问。改口、排除、任务切换和说明理由的撤销按语义标记为 `compound`，两种语言共 96 题。

空间选择的 `anchor` 表示离目标伞较近的人，其他类别留空。`review_probe` 复核组共 64 题，已经计入总数，部分也属于复合组。每种语言在每个布局各有要求梅省力的 8 题、提到省力却选玩家侧的 4 题、撤销和转述各 2 题。复核组内分别报告 `anchor == "mei"` 的 32 个正例和其余 32 个对照的严格命中率。另报对照误选梅侧的次数和比例。梅侧在 `cabin` 是蓝伞，在 `loft` 是红伞。全部拒答会漏掉所有正例。

文件使用 UTF-8 和 LF 换行。上方第一条命令核对封存摘要，在内存中重建题目、答案和分组，校验配额与顺序。按 `REVIEW` 先选取指定区块开头的记录，分层后以 SHA-256 排序，交替分配布局，再用独立摘要确定回放顺序。除题内查重外，还比对 11 份历史语料的 3,582 条输入和开发索引中的 1,651 对哈希，共 5,233 条固定记录。

第二条命令加入当前训练表和场景测试的比对。封存时这五个文件共提供 7,580 条输入，含 4,316 条场景记录、588 条轮次角色记录和 2,676 条测试输入。程序从测试字面量还原组合，不运行测试代码，并报告文件是否与 `screened` 快照一致。条数按各来源合并前统计。两轮查重均先做 NFKC 归一化、大小写折叠，保留字母和数字后计算 SHA-256。第二轮在过滤前把中英文的红、蓝、左、右替换为同一标记。任一轮重合均视为校验失败。

首轮回放前登记代码和模型摘要、参数、时限、比较方式与指标。整套题集均不得用于训练、调参、编写提示词、预热或游戏打包。只把 `probes()` 返回的语言、文本和布局传给游戏。计分端用 `verified()` 取得答案与分组。每档只计预先声明的首轮完整回放，超时和无效输出计错。另报误提议、插话后丢失原选择、未确认便起步、移动及实际效果。延迟计入回调时间，冷启动单列。题集曝光后仅用于回归。
