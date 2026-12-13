# Rain House 0.6 · Follow-up test and replay

[中文说明](#中文测试说明) · [Protocol](../benchmarks/field.lock.json) · [Paired results](../benchmarks/results/2026-12-13-field/trials.csv) · [Per-class counts](../benchmarks/results/2026-12-13-field/summary.json)

After “Bring an umbrella”, Mei has two possible objects and no permission to move. Does the next sentence select the right one, cancel, change tasks, ask for clarification or start a separate conversation? We test the **host's observable decision**, including when it should leave the choice open. A matching fact ID counts as a correct aside. This does not score literary quality, verify general knowledge or sample real players.

![First pass by tier and adapter](../docs/figures/field-en.svg)

## What was held back

1. An independent AI agent received the scene contract and wrote 112 synthetic bilingual turns without access to the implementation, development cases or earlier results. Case folding and removing punctuation and spaces exposed two full-string repeats against earlier data or preceding cases. We retained 78 Chinese and 32 English inputs. The [original inputs](../benchmarks/results/2026-12-13-field/original.json) include “红伞” and “蓝”, which already appeared in the reference data. Similar meanings and short expressions can still overlap. There was no independent human adjudication.
2. [12fa5b7](https://github.com/ehu66666y/gamecue-ai/commit/12fa5b7) records the file hashes, exclusions, metrics, ordering and designated primary run. [467e4c3](https://github.com/ehu66666y/gamecue-ai/commit/467e4c3) freezes the adapter and runner before scoring. The captured environment also hashes behavior.json, a separate optional hint profile added to Git later and unused by the field adapter. Local Git history documents the sequence. The commits were pushed together, so they do not establish a third-party timestamp. The accepted file has SHA-256 `c84a0f677c9a82fc93c9d261c6375b888f935e709899135ebdfefbb7d4b97f17`.
3. Python supplies only language, input and layout. The Godot runner does not receive the answer key. It restores a fresh two-umbrella offer per case, 56 original layouts and 54 swapped layouts. In the original room red is closer to the player and blue closer to Mei. In the loft those colors swap. It records preview IDs, authored fact IDs, cancellation, clarification, abstention and timeout. It compares the active offer, movement and inventory or stove state after three physics steps without confirming. A wrong preview is an error even if blocked later.
4. The [earlier 0.6 adapter](../godot/demo/room_turns.gd) and the [new session](../godot/demo/companion_session.gd) see the same sequence in fresh processes. The new one runs first in each pair. Three configurations × two adapters × three runs yield **1,980 observations of 110 distinct inputs**. The first attempt at each input sets accuracy. No output changed class across repetitions within any one configuration. Repetition measures stability. It does not enlarge the test set.
5. The first Review run was designated in advance. The 0.5 cabin tasks, 42 development examples, 32 follow-ups and model-only timing probes have their own protocols. Mixing them would erase differences in difficulty and tuning. These results are now public. Future work should use this set for regression and collect a new blind set.

## Results and uncertainty

| First run | Exact | P50 ms | P95 ms | P99 ms | Max ms | Wrong concrete previews |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Review · earlier | 42/110 | 0.107 | 13.484 | 15.953 | 22.531 | 0 |
| Review · session | **79/110** | 0.163 | 0.421 | 0.451 | 0.460 | **1** |
| Intent · earlier | 42/110 | 0.105 | 13.477 | 15.990 | 16.090 | 0 |
| Intent · session | 79/110 | 0.161 | 0.418 | 0.455 | 0.486 | 1 |
| Offline · earlier | 31/110 | 0.097 | 0.346 | 0.380 | 0.382 | 0 |
| Offline · session | 79/110 | 0.157 | 0.415 | 0.453 | 0.467 | 1 |

The Review comparison gained 40 cases and lost 3, a net **+33.6 percentage points**. The regressions were #50, #69 and #98. Median latency rose. The long tail fell when retrieval was available, while the no-weight path got slightly slower. **No sentence here invoked the decoder.** All three new configurations got the same total. These data support the session changes on this task. They cannot show a gain from Qwen, a generic inference speedup or general player accuracy. The [separate cached reader test](../benchmarks/TURNS.md) includes actual inference.

| Review outcome | Count | Reading |
| --- | ---: | --- |
| Correct / incorrect | 79 / 31 | 71.8% / 28.2% |
| Chinese / English | 56/78 · 23/32 | 71.8% · 71.9% |
| Right object / requested preview | 29/48 | 19 missed, including turns with corrections |
| Right object / all concrete previews | 29/30 | One unsolicited stove preview |
| Red / blue / door / stove | 8/16 · 12/16 · 4/8 · 5/8 | Exact object, with swapped layouts |
| Cancel / clarify / narrative | 5/8 · 5/8 · 11/12 | Three missed cancellations and four unsolicited cancellations. Keep manual Stop available |
| Breakfast / forecast / joke / greeting / unknown | 6/7 · 6/7 · 6/6 · 3/6 · 8/8 | 29/34 correct side replies, all 34 retained the offer |
| Started / moved / changed inventory or fire | 0 / 0 / 0 | Observed before confirmation, over the stated window |

The descriptive 95% [Wilson score interval](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) for 79/110 is **62.8–79.4%**. The earlier 42/110 gives 29.6–47.5%. For zero observed moves in 110 trials, the same interval reaches 3.4%. These are binomial reference ranges under an independence assumption. Shared authorship, similar wording and one scripted setting weaken that assumption. **No representative population estimate or safety guarantee follows.** Reporting behavior groups follows the approach of [Ribeiro et al., ACL 2020](https://aclanthology.org/2020.acl-main.442/). The authors of that paper did not evaluate GameCue.

### Read the failures

- #2 “Head over to the door and wait for me there.” The stop rule wins over the intended trip. #48 contains a change of mind and is also cancelled.
- #67 “我自己会生炉子，小时候家里就有一个” describes personal experience. Mei incorrectly previews lighting the stove. This also displaced the umbrella offer. The lost-offer metric covers only the 34 intended asides. Keep confirmation for every consequential action.
- #88 “停停停，先啥都别干” is routed to unknown. The case started from a pending choice, so it does not test stopping a character already in motion. Keep a dedicated interrupt independent of language.
- #98 “我好像听见敲门声了，你到门口看看” now gets a cautious acknowledgement. The earlier adapter proposed the requested door. The CSV includes every error, with one-based case numbers.

## Reproduce or inspect offline

The machine was a Ryzen 9 9950X3D2 running Windows x64 build 26200, Godot 4.8 headless with a 60 FPS cap. The native model runtime was configured for four CPU threads. This is not a four-core cap on the whole process. [Environment and file hashes](../benchmarks/results/2026-12-13-field/environment.json) identify the engine, DLLs, source, model quantizations and thread count. The Review configuration loads BGE Small Chinese Q8 and Qwen2.5-0.5B-Instruct Q4_K_M. Intent uses the same single encoder. The shipped Full demo uses a different fitted pair.

The monotonic timer starts immediately before submission and ends when the host settles the reply. It includes waiting for callbacks, errors and misses. Percentiles sort microseconds and select rank ceil(p × n). The three Review session runs together yielded P50/P95/P99 of 0.161/0.419/0.457 ms. The first startup wait was 1,433.412 ms, followed by 166.649 ms of idle prefill. Setup, typing, display, frame presentation, player confirmation and travel are outside response timing. The fixed order and a potentially warm file cache limit performance comparisons.

From the extracted data archive or repository, use Python 3.11 or later. The checks below need no model, network or game installation.

```sh
python benchmarks/field.py --check
python benchmarks/field_audit.py --check
python benchmarks/field_chart.py --check
python benchmarks/crowd.py --check
```

For a new timed replay use a source checkout and a trusted, unpacked **Review staging project**. Set `$engine` to Godot 4.8 and `$kit` to the folder containing `addons/gamecue_ai/native/`, `gamecue/bundle.json` and both verified GGUF files. See the [packaging guide](BUNDLING.md). A packed player executable or the two-encoder Fitted Kit alone will not supply this layout. Choose a new output directory. The archived records stay intact.

```powershell
python benchmarks/field.py --engine $engine --kit $kit --out .artifacts/my-field-run
python benchmarks/field.py --check --out .artifacts/my-field-run
```

## 中文测试说明

这一轮只回答一个具体问题。小梅已经问过要哪把伞，玩家接下来随口说一句，游戏会给出什么决定？测量对象是**游戏最终收到的提议或回复类别**。闲聊按预写事实编号评分，无法据此评价自由对话质量。

![同一组题在三档配置下的新旧结果](figures/field-zh.svg)

- **怎么防止看题调参？** 独立 AI 智能体只知道场景约定，未接触实现、已有样例和预测结果。它编写 112 句模拟玩家口语，去重后保留中文 78 句、英文 32 句。先锁题目摘要、评分标准和主配置，再提交推理代码与计时器。引擎只拿语言、句子和布局，答案由外部脚本比对。这里没有真实玩家招募或独立人工复标。Git 历史能核对先后顺序，提交在同次推送中公开。
- **怎么保证比较公平？** 同一组 110 句，同序、同机、同一套模型，分别跑 0.6 早期逻辑和新逻辑。每次重置选伞场景，56 句使用原布局，54 句对调两把伞。三种配置、两套逻辑、各跑三轮，逐句留下 1,980 条记录。每组只拿首轮算准确率，后两轮检查波动。各组都没有跨轮改变答案类别。固定先跑新版，缓存和系统调度仍可能影响时间。
- **真正改对多少？** 主配置首次从 42/110 提升到 79/110，改对 40 句，改错 3 句。中文 56/78，英文 23/32。31 个错误都按错误计。48 条期望具体动作的请求只命中 29 条。共提议 30 次，29 次目标正确。34 次闲聊都保留选伞状态，答对 29 次。8 条停步表达只认出 5 条，游戏必须另留独立停止键。
- **最值得注意的错例**是第 67 句“我自己会生炉子，小时候家里就有一个”。系统误提议生火。测试未点击确认，检查了三次物理步进后的坐标、背包和炉火，共观察到零次擅自执行。这组样本无法证明误执行风险为零，也没有检验高速移动中的所有打断情况。
- **耗时怎么算？** Windows x64、Godot 4.8 无界面模式、60 FPS 上限、推理库四线程。从提交算到宿主收到稳定结果，包含异步等待和错误，排除模型加载、提示前缀预热、显示、人工确认与走路。原始微秒升序排列，取向上取整的百分位。主配置首轮 P50 为 0.163 ms，P95 为 0.421 ms，P99 为 0.451 ms。首次等待模型约 1.43 秒，另有约 167 毫秒预热。这 110 句未触发解码复核，三档新版都是 79 句正确。不能把快速路径的时间写成模型推理耗时。
- **为什么给区间？** 用 Wilson 二项比例区间展示小样本的不确定性。79/110 的 95% 参考区间约为 62.8%–79.4%。即使 110 次里都没走，零次的同一算法上限仍约 3.4%。题目来自同一作者和单一场景，表达也有关联，不能直接预测市场中玩家的准确率。

下载 [测试数据包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-benchmarks-0.6.0.zip) 后解压打开 `index.html`，可以在离线环境中读图。用上面的四条 Python 命令复算。重新计时需要另备生成版的开发工程与本机模型。下一次开发请将已公开的 110 句当作回归集，另准备未参与调试的新题。
