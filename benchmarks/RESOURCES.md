# CPU budgets and CUDA fitting / 渡口场景的 CPU 配额与 CUDA 训练

**GameCue AI · 13 December 2026 · Windows 11 x64 · Godot 4.8**

The new ferry player and fitted project use **one thread per encoder** by default. With a four-core allowance, one and two threads both got 96 of 104 decisions right on the first call. The whole Godot job averaged 0.354 and 1.159 logical CPUs respectively. Two threads cut worker P95 from 5.351 to 3.128 ms, but callback P95 stayed near one frame in both runs. The earlier [paired specialist results](SPECIALISTS.md) used two threads per encoder and a separate 16 ms budget.

新版渡口播放器和拟合项目默认**每个编码器一个线程**。给四核配额时，两种设置的首测都是 96/104。双线程让推理工作更快，但两者的回调 P95 均约一帧，单线程给游戏留下了更多 CPU 余量。早期双模型成绩使用每个编码器两个线程、16 毫秒预算，仍按当时配置解读。

![First-call accuracy under CPU limits, missed requests, timeouts, backend errors, and CUDA training duty and time / CPU 配额下的命中、遗漏、超时、后端错误与 CUDA 训练耗时](results/2026-12-13-specialists/resources/resources.svg)

## What changed / 帧策略改了什么

A slow load can depress Godot’s rolling FPS estimate. The [baseline](results/2026-12-13-specialists/resources/baseline/limits.json) used that estimate to skip a request if a frame appeared too long. The [revised policy](../godot/addons/gamecue_ai/frame_policy.gd) uses the explicit FPS cap for this early rejection. The elapsed-time check, inference budget and late-result fallback still apply. The two captures have matching input, profile, encoder, engine, runtime and driver hashes. Only `frame_policy.gd` changed among the archived add-on hashes, from `23d1ddd495d6` in `18605d8` to `9b68030fc32e`.

加载时的低帧率会拖低近期平均值。旧版据此预判一帧来不及，就提前返回保底。新版只用明确设置的帧率上限做这项预判，仍检查已用时间、推理预算和结果是否过期。两版归档中，输入、配置、模型、引擎、原生运行库和测试脚本的散列相同，插件脚本仅帧策略变动。

- **Quarter core, one thread.** First-call hits rose from 66 to 94. Budget skips fell from 56 to zero. The new P95 was 18.123 ms, yet `blind-013` took 260.127 ms and returned a stop. The next request, `blind-014`, returned a backend error. A 34 ms deadline can reject a late decision while the callback itself still arrives late.
- **Half core, two threads.** The old 0.268 ms P95 hid 78 skips, five timeouts and six backend errors. The worst call took 359.956 ms. Both builds scored 40/104 here, exactly the score for returning fallback every time.
- **Across all ten settings and both passes**, skips fell from 436 to zero. Timeouts rose from 29 to 64 and backend errors from 171 to 422. Each build returned 28 wrong active answers, including the inn for `qa-016` and the fare for `qa-030`. Neither build proposed a wrong movement or delivered an active choice at or beyond 34 ms in this run. Correct first calls totalled 762 and 789 of 1,040 respectively. These totals reuse the same inputs.

四分之一核、单线程的首测命中从 66 提升到 94，跳过从 56 降到 0。新版 P95 为 18.123 毫秒，最慢的 `blind-013` 却用了 260.127 毫秒才返回停步，紧随其后的请求报后端错误。34 毫秒时限能挡住过期的有效建议，无法保证主线程按时收到回调。

半核、双线程旧版 P95 仅 0.268 毫秒，却跳过了 78 条，另有 5 次超时、6 次后端错误。最慢一次耗时 359.956 毫秒。两版都只对了 40 条，和每次都保底同分。十档合计，每版含复测 2,080 次。跳过 436 → 0，超时 29 → 64，后端错误 171 → 422。两版各有 28 次错答，均未出现错误移动建议或逾期有效回复。首测正确总数从 762 提升到 789，分母都是 1,040 次重复使用的测试请求。

| All calls 含复测 | Active 有效 ID | Halted 规则拦停 | Low confidence 低置信 | Skipped 跳过 | Timed out 超时 | Backend error 后端错 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Before 改前 | 780 | 408 | 256 | 436 | 29 | 171 |
| After 改后 | 837 | 480 | 277 | 0 | 64 | 422 |

## Additional runtime sweep / 后续运行库复测

The chart above compares two earlier sweeps. A [third sweep](results/2026-12-13-specialists/live/limits.json) tested a new CPU interrupt callback and the single-encoder Auto guard. This CPU test uses Fast. It cannot attribute changes to the Auto guard. At 4, 2, 1, 0.5 and 0.25 nominal logical CPUs, one thread got **96, 96, 96, 95 and 95** first calls right out of 104. At 0.25, one repeat callback took 179.023 ms. Two threads had 60 backend errors and 20 timeouts in 104 first calls at that cap. The worst first callback took 454.818 ms. CPU scheduling can delay the game even when an inference worker checks a deadline.

三次限额实验共 6,240 次请求，没有过期后仍给出有效建议的记录。回调本身可能迟到。第三轮 1/4 核配额下，单线程首次调用 P95 为 16.702 毫秒，重复请求最慢达到 179.023 毫秒。双线程首次只命中 40/104。请保留手动输入和保底路径。每档只跑一轮，不能据此推断真实手机帧率。[逐项记录](results/2026-12-13-specialists/live/limits.jsonl) · [常规复测](SPECIALISTS.md#runtime-follow-up--运行时复测)

## Reading the CPU records / CPU 原始记录怎么看

[Runner](limits.py) · [Scene loop](limits.gd) · [Windows job](win_budget.py) · [Before, raw](results/2026-12-13-specialists/resources/baseline/limits.jsonl) · [After, raw](results/2026-12-13-specialists/resources/current/limits.jsonl) · [After, summary](results/2026-12-13-specialists/resources/current/limits.json)

A Ryzen 9 9950X3D2 provided 16 physical cores and 32 logical processors. Windows restricted the whole headless Godot process tree, including game-side scripts, workers and startup. Each selected physical core contributed one logical processor. A job-wide cycle limit also applied, rounded down to 1/10,000 of machine capacity. The nominal limits were 4, 2, 0.9984, 0.4992 and 0.2496 logical CPUs. **CPU** below is measured job user plus kernel time divided by elapsed job time, including startup and repeats. Short-run averages can differ from the requested rate. This probe omits rendering, a live level, physics load and actual character movement.

整台机器有 16 个物理核、32 个逻辑处理器。每个入选物理核只取一个逻辑处理器，再给整个 Godot 进程树设置周期配额，脚本和推理共用。配额按整机万分之一向下取整。表中 CPU 是整次运行的用户态与内核态时间之和除以墙钟时间，包含启动和复测。短测可偏离名义配额。这里运行无界面测试循环，未施加实景渲染、关卡物理和角色移动负载。

Each configuration ran once at a **60 FPS cap**, with a **34 ms** deadline per Fast request. There were [72 guide requests](guide-v4-test.json) and [32 questions](answers-v4-test.json), evenly split between Chinese and English in each task. The frame policy was cleared before each distinct case. An immediate repeat used a fresh movement revision where applicable. No exact-answer bindings were registered. The 40 expected fallbacks count as correct when returned. A successful cached ID can repeat an earlier mistake. All 104 wall times per column enter the nearest-rank P95 and maximum, including refusals, skips and failures. Model loading is outside these request times.

每种配置各跑一轮，帧率上限 60 FPS，快速模式每次预算 34 毫秒。72 条带路口令、32 条问答，各任务中英文对半。首测前清空帧策略缓存，随后立即复测，带路请求换用新版本号。未绑定按钮直答。40 条预期保底的请求返回保底也算正确，缓存可能重复先前的错答。每列时延都覆盖 104 次回调，按最近秩计算 P95，包含跳过、拒绝和失败，不含模型加载。

**T** is the encoder thread count. Scores show correct **(missed + wrong active)** out of 104. **S/T/E** counts budget skips, timeouts and backend errors. These statuses can overlap the score categories. Cache counts only repeat hits. All latencies are milliseconds.

**T** 为编码器线程数。成绩按 **正确数（漏答或漏走 + 错答或误建议）** 列出，每格共 104 次。**S/T/E** 依次为预算跳过、超时、后端错误，和判对判错有重叠。Cache 是复测中的缓存命中数。耗时单位为毫秒。

### Current / 改后

| Cap 核 | T | CPU | First 首测 | S/T/E | P95 / max ms | Repeat 复测 | S/T/E | P95 / max ms | Cache |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 1 | 0.354 | 96 (6+2) | 0/0/0 | 16.691 / 16.719 | 96 (6+2) | 0/0/0 | 16.658 / 16.816 | 60 |
| 4 | 2 | 1.159 | 96 (6+2) | 0/0/0 | 16.698 / 16.722 | 96 (6+2) | 0/0/0 | 16.659 / 16.692 | 60 |
| 2 | 1 | 0.348 | 96 (6+2) | 0/0/0 | 16.701 / 16.731 | 96 (6+2) | 0/0/0 | 16.660 / 16.754 | 60 |
| 2 | 2 | 1.155 | 95 (7+2) | 0/1/0 | 16.873 / 38.977 | 96 (6+2) | 0/0/0 | 16.655 / 16.771 | 59 |
| 1 | 1 | 0.338 | 95 (7+2) | 0/1/0 | 16.705 / 46.274 | 96 (6+2) | 0/0/0 | 16.658 / 16.668 | 59 |
| 1 | 2 | 0.928 | 41 (63+0) | 0/18/61 | 63.140 / 90.903 | 41 (63+0) | 0/1/78 | 0.250 / 34.335 | 1 |
| 0.5 | 1 | 0.365 | 96 (6+2) | 0/0/0 | 16.696 / 17.621 | 96 (6+2) | 0/0/0 | 16.659 / 16.663 | 60 |
| 0.5 | 2 | 0.529 | 40 (64+0) | 0/18/62 | 62.353 / 333.673 | 40 (64+0) | 0/1/79 | 0.280 / 60.000 | 0 |
| 0.25 | 1 | 0.255 | 94 (8+2) | 0/2/1 | 18.123 / 260.127 | 95 (7+2) | 0/1/2 | 16.658 / 45.309 | 58 |
| 0.25 | 2 | 0.267 | 40 (64+0) | 0/21/59 | 63.468 / 67.366 | 40 (64+0) | 0/0/80 | 0.295 / 0.330 | 0 |

### Baseline / 改前

| Cap 核 | T | CPU | First 首测 | S/T/E | P95 / max ms | Repeat 复测 | S/T/E | P95 / max ms | Cache |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 1 | 0.312 | 96 (6+2) | 0/0/0 | 16.693 / 16.720 | 96 (6+2) | 0/0/0 | 16.659 / 16.683 | 60 |
| 4 | 2 | 1.196 | 96 (6+2) | 0/0/0 | 16.691 / 16.727 | 96 (6+2) | 0/0/0 | 16.658 / 16.682 | 60 |
| 2 | 1 | 0.342 | 96 (6+2) | 0/0/0 | 16.691 / 16.743 | 96 (6+2) | 0/0/0 | 16.656 / 16.682 | 60 |
| 2 | 2 | 1.190 | 96 (6+2) | 0/0/0 | 16.687 / 16.702 | 96 (6+2) | 0/0/0 | 16.658 / 16.687 | 60 |
| 1 | 1 | 0.336 | 96 (6+2) | 0/0/0 | 16.701 / 17.983 | 96 (6+2) | 0/0/0 | 16.657 / 18.163 | 60 |
| 1 | 2 | 0.975 | 40 (64+0) | 0/17/62 | 63.173 / 90.528 | 40 (64+0) | 0/3/77 | 0.263 / 63.820 | 0 |
| 0.5 | 1 | 0.352 | 96 (6+2) | 0/1/0 | 16.704 / 68.201 | 96 (6+2) | 0/0/0 | 16.660 / 17.113 | 60 |
| 0.5 | 2 | 0.459 | 40 (64+0) | 78/5/6 | 0.268 / 359.956 | 40 (64+0) | 78/0/11 | 0.212 / 0.335 | 0 |
| 0.25 | 1 | 0.223 | 66 (36+2) | 56/0/0 | 16.638 / 16.710 | 66 (36+2) | 56/0/0 | 16.650 / 16.733 | 30 |
| 0.25 | 2 | 0.256 | 40 (64+0) | 84/3/6 | 0.258 / 99.322 | 40 (64+0) | 84/0/9 | 0.184 / 0.325 | 0 |

## CUDA fitting / CUDA 训练

[Training runner](gpu_budget.py) · [All timing blocks](results/2026-12-13-specialists/resources/gpu.jsonl) · [CUDA summary](results/2026-12-13-specialists/resources/gpu.json)

On an RTX 5090 with PyTorch 2.14.1+cu130 and CUDA 13.0, we reused fixed BGE Small zh Q4_K_M vectors for training and validation. Each fit trained three classifier heads per task, 80 optimizer steps per head, 480 steps total. One warm-up was excluded. The 12 timed fits rotated four settings over three rounds with seed 42. All 12 produced identical hashes for the fitted heads and metrics. This measures training and validation of small classifiers. Player inference uses the CPU. Encoding, imports, downloads and packaging are outside the timed fits.

RTX 5090 上使用已准备好的训练集和验证集向量。每个任务训练三个分类头，每个 80 步，合计 480 步。预热一次，随后轮换四档设置，每档三次，种子固定为 42。12 次拟合的分类头散列和指标散列分别一致。此处计时覆盖小型分类器训练与验证，不含向量提取、导入、下载和打包。玩家端推理使用 CPU。

Every four steps, the runner synchronizes a CUDA event, then yields for zero, one, three or seven times the preceding work interval. **Duty** divides work time by work plus yielding over those blocks. This software schedule includes CPU dispatch and synchronization. It leaves the GPU shared and does not measure hardware utilization. **Peak / limit** refers to PyTorch allocator reservations, excluding other processes and allocations outside that allocator. The observed 66 MiB peak stayed below the smallest 512 MiB ceiling, so these trials do not locate the out-of-memory threshold.

每四步同步一次 CUDA 事件，再按前一段工作时间的 0、1、3 或 7 倍休眠。实测占空比按各段工作时长之和除以工作与让出时间之和，包含 CPU 提交和同步开销。显卡仍由系统共享，这个比例不能当作硬件利用率。显存只统计 PyTorch 分配器的保留峰值和上限，不含其他进程及分配器外的显存。峰值始终为 66 MiB，最低限额仍有 512 MiB，尚未测出显存不足的边界。

| Target 目标 | Duty 实测 | Peak / limit MiB | Events ms | Paced ms | Total ms | Total range ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100% | 99.84% | 66 / 4096 | 251.120 | 255.537 | 258.849 | 232.494 – 263.671 |
| 50% | 47.14% | 66 / 2048 | 255.531 | 571.845 | 575.305 | 570.362 – 629.305 |
| 25% | 24.24% | 66 / 1024 | 257.387 | 1124.465 | 1127.655 | 1121.446 – 1163.012 |
| 12.5% | 12.32% | 66 / 512 | 258.767 | 2241.551 | 2244.946 | 2202.882 – 2249.303 |

The Events column sums CUDA event intervals per fit. Paced includes deliberate waits. Total also includes final work after the last pacing block. Each column uses the median of three fits, except the highest reservation and the total-time range. With only three fits, nearest-rank P95 equals the maximum.

Events 为每次拟合累计的 CUDA 事件区间，Paced 包含主动让出的时间，Total 还包含最后一段之后的收尾。除显存峰值和总耗时范围外，均取三次的中位数。每档只有三次，最近秩 P95 等于最大值。

## Recheck or calibrate / 离线复核与本机校准

From the repository root, Python 3.11+ can recompute both CPU summaries, CUDA timing and the chart from archived data. No engine, GPU or model files are required. Omit `--check` to redraw the SVG.

在仓库根目录使用 Python 3.11 或更高版本即可离线复核两组 CPU 记录、CUDA 数据和图表。去掉 `--check` 会重绘 SVG。复核无需引擎、显卡或模型文件。

```sh
python benchmarks/resource_report.py --check
```

For a new Windows run, use a [fitted ferry kit](../docs/SPECIALIZATION.md), a local Godot 4.8 console executable and new output directories. The CPU harness requires 64-bit Python and a single processor group. CUDA collection additionally needs compatible PyTorch and at least 4 GiB of GPU memory. Run these separately on an idle device. Check the worst frame, timeouts, wrong active IDs and CPU use again inside your own rendered level before setting a deadline.

在自己的 Windows 设备上校准时，准备渡口拟合包、本地 Godot 4.8 控制台程序和新的输出目录。CPU 采集需 64 位 Python 和单一处理器组。CUDA 采集另需兼容的 PyTorch 与至少 4 GiB 显存。两项分开在空闲时执行，再到真实渲染关卡复查最慢帧、超时、错误建议及 CPU 占用，最后再选时限。

```powershell
python benchmarks/limits.py --engine $engine --kit $kit --out .artifacts/my-cpu-run
python benchmarks/gpu_budget.py --engine $engine --kit $kit --out .artifacts/my-gpu-run
```
