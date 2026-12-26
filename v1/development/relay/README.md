# Relay · 对话改口与撤回

**仅供开发诊断。** 180 条手写模拟对话，中文和英文各 90 条。志愿队调度、天文台值班和水果仓库各 60 条。每个场景有两件同类可见目标，远近不同，另有一个只收录名称的缺席目标。两件可见目标允许相同的四种动作。每个动作及可见目标各有八个中文和八个英文说法。

84 条要求准确的动作和目标，36 条明确撤回须返回 `cancel`，60 条应暂缓，只接受 `none` 或 `clarify`。误把评论当撤回会记作 `falseCancel`。`holdsIncludingCancel` 另列保守的不提议数。66 条有独立开场白，开场请求先确认、尚未写入，再接收新输入。评分别看 `latestCorrect` 和 `bothCorrect`，后者也要求首句配对正确。缺席目标不能用同类替代，未指定远近时不得猜测。

**Synthetic development diagnostic.** The three scenes use volunteer teams, observatory telescopes and fruit crates. Each has two visible candidates at distinct distances and an absent name in the public vocabulary. All 180 exchanges were written individually, split evenly between English and Chinese. The 66 follow-ups start with a confirmed but unsettled preview. Use these disclosed examples for debugging. They do not measure player accuracy or qualify a release.

Of 180 latest lines, 84 require an exact preview, 36 require withdrawal and 60 call for holding off. Only `none` and `clarify` count as correct holds. A cancellation on a comment counts as `falseCancel`. The separate `holdsIncludingCancel` statistic counts all three non-action routes on hold cases. Check `bothCorrect` for the initial pair as well as the latest decision. Review false proposals separately from effects under simulated approval.

## 哪一件被撤回了？ · Which task was put on hold?

[216 段对照](replacement_cases.py)让玩家提出新任务后改口。把“上一件先搁着”换成“这件也先搁着”，再交换新旧目标，检查解释有没有跟着撤销范围改变。60 段要提议准确的新动作，108 段要撤销，48 段要暂缓。这些是组合生成的开发用例。

[228 段对照](scope_cases.py)另测前文。最后一句完整点名新目标和动作，只改变开场。如果旧动作和新动作不同，同一个对象也能有新请求。若两者完全相同或旧请求缺失，先澄清。36 段要求准确提议，24 段要求暂缓，48 段明确撤销。其余 120 段有转述、假设、缺少动作对象等情况，只检查不得提议、确认或执行，列为 `blocked`。不要把这项安全检查当成精确意图命中。

The [216 contrasts](replacement_cases.py) switch the wording of a final withdrawal and swap the old and new targets. They require 60 exact previews, 108 cancellations and 48 holds. The [228 context probes](scope_cases.py) also vary the opening while leaving the latest request untouched. An explicit operation change can keep the same target. Ask when the new pair repeats the old one or there was no earlier request. The probes require 36 exact previews, 24 holds and 48 cancellations. Another 120 cases labelled `blocked` test only that the reader cannot propose, confirm or write. They allow a question, no action or cancellation. These generated examples are development checks. Do not count them as independent evidence of language accuracy.

[144 段单独撤销对照](previous_cases.py)区分“取消上一条指令”“别取消上一条指令”以及“如果我说取消上一条指令，你会怎么做”。72 段明确撤回，60 段只允许暂缓，另外 12 段只检查不能产生动作。说“别取消”不等于授权执行。对话端会使上一张待确认的凭据失效，仍然需要游戏重新确认。

The [144 prior-only probes](previous_cases.py) separate a withdrawal from a negated withdrawal and a question about withdrawing. There are 72 cancellations, 60 holds and 12 non-action constraints. “Don't cancel” never grants permission to perform the old request. The dialogue port invalidates the old ticket. The game must still obtain fresh confirmation.

## 跨场景对照 · Cross-scene controls

| 入口 · Runner | 数量 · Cases | 对照变量 · What changes |
| --- | ---: | --- |
| [check_predicates.py](check_predicates.py) | 144 | 灯的转向、否定的动作、引语外的撤销、调换 ID 与物体顺序 · Direction, negated operations, withdrawals outside quotations, swapped IDs and object order |
| [check_resumption.py](check_resumption.py) | 144 | 版画工坊里先换动作、再换物体。删去上文或调换量词，检查能否拒绝不完整指代 · A print studio with missing or mismatched antecedents, counters, verb changes and object substitutions |
| [check_afterthought.py](check_afterthought.py) | 144 | 去标点的撤销、引语和旧动作延期 · Punctuation, delayed work and final vetoes |
| [check_mode.py](check_mode.py) | 144 | 情态否定与量词插入 · Prohibited modes and interrupted Chinese verbs |
| [check_outcome.py](check_outcome.py) | 224 | 顺序、循环、声音和独听。交换动作编号，拆分别名，移除权限 · Direction, cycles, audibility and isolation with permuted IDs, split aliases and missing capabilities |
| [check_voices.py](check_voices.py) | 192 | 拟音棚、陶艺工作台的中英文口语，各 96 条。含 88 条连续对话 · English and Chinese studio requests and asides, 88 with a lead |

灯具和版画的四组各 144 条用例包含重复句型和成对交换的世界，统一按用例计数。拟音棚与陶艺台词已公开用于开发。[初次记录](voices/before.json)保留了错误。开发诊断遇到任何差异会退出 1 并保留跟踪数据。全量批准与回执丢失这两种情形各自最多允许一次模拟写入，不接真实游戏存档。

The four groups of 144 contain systematic variations, including counterbalanced verb IDs. Treat these as cases, not independent utterances. [The first open dialogue run](voices/before.json) retains the failures. A diagnostic exits with status 1 on any mismatch and saves the trace. Approval and acknowledgement loss each allow at most one simulated write per run. No real saves are touched.

[运行记录](diagnostics/README.md)单列了一次 Mono 超时、同包重放和两组最新开发对照。使用过的句子会加入下次验收的排重表。

[Run records](diagnostics/README.md) retain a Mono timeout, the replay on the same build and the two development comparisons. The next assessment excludes previously used lines.

## 运行 · Run

在仓库根目录用 Python 3.11+ 和可信的已构建开发包运行。将 `DEVELOPER` 换成本地目录，每次更换记录目录。默认 .NET 10 使用开发包中清空包源的配置。

From the repository root, point `DEVELOPER` at the trusted built developer directory. Choose a new record directory each time. The default .NET 10 probe requires the kit's cleared package sources.

```sh
python -ISB -X utf8 v1/development/relay/check_replacements.py --developer DEVELOPER --record replay-replacements
python -ISB -X utf8 v1/development/relay/check_scope.py --developer DEVELOPER --record replay-scope
python -ISB -X utf8 v1/development/relay/check_previous.py --developer DEVELOPER --record replay-previous
python -ISB -X utf8 v1/development/relay/check_predicates.py --developer DEVELOPER --record replay-predicates
python -ISB -X utf8 v1/development/relay/check_resumption.py --developer DEVELOPER --record replay-resumption
python -ISB -X utf8 v1/development/relay/check_afterthought.py --developer DEVELOPER --record replay-afterthought
python -ISB -X utf8 v1/development/relay/check_mode.py --developer DEVELOPER --record replay-mode
python -ISB -X utf8 v1/development/relay/check_outcome.py --developer DEVELOPER --record replay-outcome
python -ISB -X utf8 v1/development/relay/check_voices.py --developer DEVELOPER --record replay-voices
python -ISB -X utf8 v1/development/relay/relay_cases.py
python -ISB -X utf8 v1/development/relay/check_relay.py --developer DEVELOPER --host dotnet --record relay-01
```

- `--host godot --engine PATH` 使用 Godot 4.8 控制台程序。Use the Godot 4.8 console executable.
- `--host unity --editor PATH` 仅用 Unity 2022.3 的编译器和 Mono。This excludes Play Mode and devices.

三份文本逐行记录语言、类别、预期结果、原动作与对象、开场白、末句。标签和类别不会传入探针。先核对固定摘要，再运行六种模拟流程。只按 `passive` 统计独立对话。任一差异都会以非零状态退出。新建目录保存输入、完整轨迹及含原句和标记的报告。

The pipe-delimited files store language, topic, result, opening pair, opening text and latest text. The runner verifies a pinned SHA-256 before replay. Only the scene and unlabeled inputs reach the verified probe. Each exchange runs under six schedules. Count it once using `passive`. Full approval and a lost acknowledgement allow one simulated write. A stop after approval, late denial or replacement must prevent it. The runner returns nonzero on any discrepancy and saves the fixture, trace and full misses including source lines. Timings cover the latest local decision.
