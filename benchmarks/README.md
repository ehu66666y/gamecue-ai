# GameCue AI measurements / 端侧实测

**[0.8 Edge Study](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Edge-Study-0.8.0.zip)** · [Questions, controls and limitations](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/TESTING.md#edge) · [每项实验的目的、对照与限制](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/TESTING.zh-CN.md#edge)

The games are simple teaching examples. The separate Edge Study ZIP includes the new observations, bilingual charts and 18 offline checks. From its extraction root run `python -I -B -S verify.py` with Python 3.11+. The historical measurements below remain in the regular Benchmarks kit.

小游戏用来说明如何接入。0.8 的记录、双语图表和 18 项离线核对程序单独放在专项包里。解压后用 Python 3.11 或更高版本在包根目录运行 `python -I -B -S verify.py`。下列往期结果继续保留在常规基准包。

**[0.7 fourth study / 第四轮 320 句三策略对照](../docs/SCOPE.md)** · [Method / 方法](SCOPE07.md) · [Paired CSV / 配对统计](results/2026-12-14-scope/paired.csv) · [2,880 observations / 原始记录](results/2026-12-14-scope/)

**[0.7 third study / 第三轮 320 句对照](../docs/RESPONSIVE.md)** · [Protocol / 方法](CADENCE07.md) · [Paired CSV / 配对统计](results/2026-12-14-responsive/paired.csv) · [1,920 observations / 原始记录](results/2026-12-14-responsive/) · [Threads and repeats / 线程与复用](results/2026-12-14-cadence/)

**[0.7 second study / 第二轮 320 句复测](../docs/REFINEMENT.md)** · [Follow-up protocol / 实验流程](REFINEMENT.md) · [Raw files / 原始数据](results/2026-12-14-refinement/)

**[0.7 paired evaluation / 1,024 句同题对照](../docs/ADAPTIVE.md)** · [Protocol / 题集](holdout07/README.md) · [6,144 observations / 逐条数据](results/2026-12-14-adaptive/) · [Review latency / 复核耗时](results/2026-12-14-adaptive/review.json)

**[0.6 protocol / 新口语测试](../docs/SESSION.md)** · [1,980 observations / 逐句对照](results/2026-12-13-field/trials.csv) · [Cache and CPU / 缓存与算力](TURNS.md) · [Crowd / 百人回放](../docs/CROWD.md)

**[0.5 Rain House / 雨夜小屋](CABIN.md)** · [Raw records / 逐项记录](results/2026-12-13-cabin/followup.json) · [21-step trace / 回放](../examples/cabin/replay.json)

**[0.4 development measurements / 特化与复核](SPECIALISTS.md)** · [CSV](results/2026-12-13-specialists/decisions.csv) · [Chart / 图表](results/2026-12-13-specialists/specialists.svg). The original 0.3.0 snapshot below remains a separate experiment. 下方保留 0.3.0 当时的完整记录。

[Live replay / 关门与误动作复测](SPECIALISTS.md#runtime-follow-up--运行时复测) · [CPU and GPU / 资源配额](RESOURCES.md) · [Motion / 动作采样](../docs/MOTION.md)

**North Bay Ferry · Windows 11 x64 (build 26200) · 2026-12-13 · Godot 4.8 · llama.cpp b13171 · AMD Ryzen 9 9950X3D2 · 4 CPU inference threads**

Project-maintained measurements on one desktop. These results describe the 0.3.0 Windows release builds. They cover neither phone performance nor other engines. No competing product was timed. Input sentences are authored bilingual test cases written with AI assistance. No player logs, microphone data or generated dialogue are included.

项目维护者在一台开发机上对 0.3.0 Windows 正式版进行实测，未测手机、其他引擎或竞品速度。中英文测试口令由开发时编写，使用了 AI 辅助。没有收集玩家对话、录音或生成文本。所有失误都保留在数据中。

[Summary JSON / 汇总](results/2026-12-13-windows-x64/summary.json) · [Environment and SHA-256 / 环境与摘要](results/2026-12-13-windows-x64/environment.json) · [Earlier build / 初版数据](results/2026-12-13-windows-x64/baseline/)

## Command outcomes / 角色指令

![Command outcomes on the calibration, unseen and regression cases. 调整后 35/48，另写的新口令 23/30，已知回归样例 16/16。](results/2026-12-13-windows-x64/commands.svg)

**30 previously unused cases.** The tuned guide matched 23 requested outcomes (14/15 Chinese, 9/15 English). It moved correctly on 14 of 20 movement requests and stayed put on 9 of 10 requests that called for no movement. “Who runs that hotel?” incorrectly sent the guide to the inn. Six requests for movement ended in a stop. Keep explicit controls available. Require confirmation for consequential interactions.

**另写的 30 条口令。** 调整后符合预期 23 条，中文 14/15，英文 9/15。20 条移动要求中正确执行 14 条，6 条留在原地。10 条应静止的输入中有 9 条停步。误走的那条是 “Who runs that hotel?”，模型误把询问经营者当作前往客栈。建议保留直接操作按钮，高影响交互须由游戏再次确认。

| Set / 数据集 | Table / 配置 | Stop phrases off / 关闭停步词 | Stop phrases on / 开启停步词 | Wrong moves on / 开启后误走 |
| --- | --- | ---: | ---: | ---: |
| [16 regression cases / 回归](../godot/data/edge) | Initial / 初版 | 8/16 | 16/16 | 0 |
| Same 16 / 同组 | Tuned / 调整后 | 12/16 | 16/16 | 0 |
| [48 calibration cases / 调校](commands.json) | Initial / 初版 | 21/48 | 22/48 | 2 |
| Same 48 / 同组 | Tuned / 调整后 | 26/48 | 35/48 | 0 |
| [30 held-out cases / 另写新口令](holdout.json) | Tuned / 调整后 | 22/30 | 23/30 | 1 |

**Read the rows separately.** The 16 release checks were written around known behaviors. The [48 command set](https://github.com/ehu66666y/gamecue-ai/commit/1d91478f10f4ec21da0ab68340e0ad821fe62c62) was fixed before the first evaluation, then used to improve destination labels, add stop phrases for prices and timetables, and change the guide's cosine threshold and minimum lead from 0.60 / 0.10 to 0.55 / 0.05. The [tuning commit](https://github.com/ehu66666y/gamecue-ai/commit/a0b24330c7415eba266e4811274634f9105fbb9b) precedes the [30 new commands](https://github.com/ehu66666y/gamecue-ai/commit/64a023a48e0f8a77b51184978d110d6072206491). The final set was excluded from tuning. These small, synthetic samples are not a population estimate. The BGE model is optimized for Chinese. Bilingual UI support does not imply equal accuracy across languages.

**三组不能合并成宣传准确率。** 16 条针对已知行为。48 条在首次测试前固定，随后用于调整候选描述、价格和时刻询问的停步词，以及角色专用的相似度和领先差值。原值 0.60 / 0.10，现值 0.55 / 0.05。对话和行囊保持原值。30 条在调整完成后另写，没有用于调参。样本量小，也没有真实玩家分布。BGE 以中文为主，双语界面不代表两种语言准确率相同。

[Current raw decisions / 现版决策 CSV](results/2026-12-13-windows-x64/commands.csv) · [Original raw decisions / 初版决策 CSV](results/2026-12-13-windows-x64/baseline/commands.csv)

The same native Godot provider evaluates each input once per setting in a disposable project, with `guard=0` first and `guard=1` second. A match compares the returned ID with the expected ID. Low confidence counts as a correct stop only when the case calls for waiting. A wrong movement means a nonstationary action different from the target. We compare decisions, not travel distance or successful pathfinding. Test latency by variant in the separate launches below. The guard order can affect label caching.

两个配置在临时 Godot 工程里用同一套原生模型依次运行，每条先关闭、再开启停步词。以实际和期望 ID 是否相同计分。仅当预期为等待时，低置信度停步才算正确。错误非静止动作记为误走。这里测决策，不衡量走到终点或寻路质量。前后调用会复用标签缓存，因此不拿这批调用比较速度。

## Windows builds / 发包与耗时

![Archive size and median model preparation by tier. 语义版首次 90 ms，生成版首次 1393.5 ms。](results/2026-12-13-windows-x64/performance.svg)

[Launch pairs CSV / 启动记录](results/2026-12-13-windows-x64/runs.csv) · [Individual events CSV / 事件耗时](results/2026-12-13-windows-x64/events.csv) · [ZIP and model hashes / 文件摘要](results/2026-12-13-windows-x64/environment.json)

| Current build / 现版 | First ready / 首次准备 | Cached ready / 缓存准备 | Fare, Chinese / 中文船费 | Fare, English / 英文船费 | Pier command / 去码头 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Intent · BGE small zh v1.5 Q8_0 | 90 / 104 | 83 / 138 | 7 / 7 | 6 / 7 | 7 / 7 |
| Generate · Qwen2.5 0.5B Q4_K_M + BGE | 1393.5 / 1421 | 1238.5 / 1276 | 179 / 186 | 186 / 193 | 7 / 7 |

**Median / p95, milliseconds.** Per build, 12 independent fresh application profiles each get a first launch and a repeat launch. Three builds × 24 launches = 72 starts, with 14 logged events per start, 1,008 events per build set. The original and updated builds were recorded separately. Profiles rotate between builds. The OS file cache was not flushed. Readiness begins after scene initialization. First use includes model extraction and loading. Repeat use includes verification and loading. The offline tier has no model to load. Its integer 0 ms readings must not be treated as a speedup. The event columns use 24 model replies per cell, excluding fallback events. Percentiles use nearest rank. With 12 samples, p95 is the maximum.

**毫秒，中位数 / 第 95 百分位。** 每个版本使用 12 个独立的应用数据目录，每个目录启动两次。三档轮换先后顺序，共 72 次启动。每次记录 14 个事件，一轮共 1,008 条。前后两版分别记录，合计 144 次启动和 2,016 条事件。未清空操作系统文件缓存。场景初始化后开始计时，首次包含解包与加载，重复启动包含校验与加载。纯离线版没有模型，计时器显示的 0 毫秒不可当作速度优势。事件列每格使用 24 条模型实测，不混入保底。百分位使用最近秩，12 条数据的 p95 等于最大值。

The intent build returns a reviewed fare line. The generation build produces a new answer. These workloads differ. The guide and bag always cap inference at embeddings. All built-in release checks ran on every launch. During these development runs the desktop was also used for normal work. Latency reflects local scheduling and load. Python's Windows platform string reports the NT version as `10.0.26200`. Windows identifies this build as Windows 11 Pro.

语义版返回预写台词，生成版生成新回答，工作量不同。带路和行囊在两个版本均只开到向量档。每次启动也运行内置回归检查。测试期间桌面仍用于日常开发，耗时受设备负载影响。Python 环境字段中的 `10.0.26200` 是系统内核版本，系统名称为 Windows 11 专业版。

## Reproduce / 复现

[Download the standalone charts and raw data / 下载图表和原始数据](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.3.0/GameCueAI-benchmarks-0.3.0.zip). Extract the ZIP and open `index.html`. The included chart builder works offline. For new measurements, use a checkout of [v0.3.0](https://github.com/ehu66666y/gamecue-ai/tree/v0.3.0) with the matching game exports and runtime.

独立附加包解压后打开 `index.html`，可直接查看图表和原始数据。重绘脚本可离线运行。如要实际重新采集，请检出 v0.3.0 源码并准备对应的游戏包和运行时。

The [collector](https://github.com/ehu66666y/gamecue-ai/blob/v0.3.0/benchmarks/collect.py) verifies that the extracted files match the supplied ZIPs, checks the expected deployment and only writes an allowlist of metrics. Use only trusted executables built from source. [Build the three exports](https://github.com/ehu66666y/gamecue-ai/blob/v0.3.0/docs/BUNDLING.md) with the reference weights. Expected folder names are the ZIP filenames without `.zip`. The [decision runner](https://github.com/ehu66666y/gamecue-ai/blob/v0.3.0/benchmarks/evaluate.py) uses the locally prepared Godot runtime. Run from the repository root. Write new results to a fresh folder. The [baseline commit](https://github.com/ehu66666y/gamecue-ai/tree/3bf234bbec43327a021d70bf183b4ad9fb6ad8c3) includes the initial test harness and command table.

按[打包说明](https://github.com/ehu66666y/gamecue-ai/blob/v0.3.0/docs/BUNDLING.md)构建三档可信程序，分别解压到与 ZIP 同名的目录。采集器逐文件核对并验证返回结果。决策检查使用本地准备好的原生适配器。下列示例从仓库根目录运行，输出到新目录，保留历史样本。

```powershell
python benchmarks/collect.py --games .artifacts/unpacked --archives dist/0.3.0 --cpu "Your CPU model" --pairs 12 --out .artifacts/measurement
python benchmarks/evaluate.py --engine $engine --output .artifacts/measurement/commands.csv
```

To rebuild the published charts without installing an engine or weights, use Python 3.11+ and the data in Git. `--check` verifies the saved reports, ID coverage and derived figures. No model runs in CI.

只想根据仓库公开数据重画图，使用 Python 3.11 或更新版本即可。`--check` 检查用例 ID、汇总和图表是否与数据一致，CI 不加载模型。

```sh
python benchmarks/render.py
python benchmarks/render.py --check
```

For examples of public reporting, see [llama.cpp benchmark formats](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench), its [hardware comparison discussion](https://github.com/ggml-org/llama.cpp/discussions/4167) and [ClickBench's dated results layout](https://github.com/ClickHouse/ClickBench#readme). This project uses small versioned CSVs and JSON beside reproducible charts. No affiliation or endorsement is implied.
