# 0.7 · How often does the game need a model? / 游戏何时需要调用模型

Compare the [second 0.7 session](REFINEMENT.md) at `2e3392c` with the responsive session. Both see the same ordered prompts. Each of the six runs starts a fresh headless Godot process in its own project and user directory. Each prompt receives a fresh offer and reset scene. The native models stay loaded. No review evidence carries across prompts, adapters or tiers.

对照组来自提交 `2e3392c` 的第二轮 0.7，实验组为本轮实现。两个版本按相同顺序接收输入。三档各跑两次，每次使用独立的 Godot 工程、用户目录和无头进程。每题重置场景和选择，模型保持加载。跨题、跨档和跨版本都不复用复核票据。

## Verify the record / 复算记录

Run from the source root or the unpacked benchmark archive with Python 3.11+.

```sh
python benchmarks/replay07e.py --check
```

Saved runs use the distance sorter from [the original revision](https://github.com/ehu66666y/gamecue-ai/tree/32dcb8f). Use that checkout for the historical capture commands below. The current release sorts mixed integer and fractional distances numerically.

[Paired CSV](results/2026-12-14-responsive/paired.csv) · [Interpretation / 解读](../docs/RESPONSIVE.md) · [Thread retest / 线程复测](results/2026-12-14-cadence/long-turns.json)

The adapter and labels were frozen at `c55950e`. The first measurements were recorded at `dc949c1`. The latest repeat record used the Grounded menu and Studio scripts. [The archived replay](GROUNDED07.md#replay-the-saved-runs) checks that record with the original `review_repeats.py` and the exact source files from that run. Use a clean checkout of `32dcb8f` for fresh repeat timings. The two-phrase thread driver pins the earlier `8f25420` scene files for capture. The post-disclosure 320-turn thread driver can retrieve two frozen scene files from local Git history for capture. All five offline checks work without Git, Godot, weights or network access.

实现与标签冻结在 `c55950e`，首轮记录保存在 `dc949c1`。更新游戏菜单和 Studio 后另做重复请求复测。两句短输入的线程测试在录制时使用 `8f25420` 的场景文件。新题揭晓后的 320 句线程复测在录制时可从本地 Git 历史读取两份冻结场景文件。上面五条离线复算命令均不需要 Git、引擎、模型或网络。

This checks the archived source and configuration hashes, ordered probe digest, sealed labels, row schema, per-run digests and recomputed summaries. A changed result or observed unconfirmed action fails verification. The command starts no engine or model. Recounting observations cannot establish fresh machine timings.

复算会检查基线文件、配置、输入顺序、封存标签、逐条字段及摘要。若统计无法重现，或出现未确认执行，则校验失败。该命令不会启动引擎或模型。复算只能证明记录内部一致，不能替代换机实测。

## Compare the right samples / 先看样本范围

The independent set has **320 cases**. Its **64** pre-labelled `review_probe` cases are included in the 320. Report this fixed subset separately from the requests that actually dispatched workers. Comparing only the latter changes the denominator when one adapter avoids a call.

独立验收共 **320 题**，其中 **64 题**预先标记为 `review_probe`。同一批题会同时给两个实现。实际进入后台的请求则各自统计。如果改进版省去部分调用，只比较剩下的后台任务就会换掉比较对象。

| Field in `summary.json` | Meaning / 含义 |
|---|---|
| `all`, `review_probe` | Full run and fixed review subset. Each reports its own `n`. / 全集与固定复核子集，分别给出样本数 |
| `correct`, `wrongPreview` | Exact matches and incorrect previews out of all cases in that slice / 当前样本范围内的完全匹配数和错误提议数 |
| `wrongTarget`, `falsePreview` | A different preview was expected, or no preview was expected. Together these equal `wrongPreview`. / 前者选错目标，后者本不应提议，两者之和为错误提议数 |
| `cancelCorrect`, `cancelN`, `executed` | Recognized cancellations, requested cancellations and observed executions without confirmation / 正确撤销数、应撤销数及观察到的未确认执行数 |
| `workerCalls`, `encoderCalls`, `decoderCalls` | Worker dispatches and observed encoder and decoder spans. Missing spans carry −1. / 后台派发次数及能观察到的编码、解码阶段次数，未记录为 −1 |
| `cacheReused`, `kvHits` | A reused review bypassed the worker. A KV prefix hit still ran the decoder. / 复用复核结果时不启动后台任务，命中 KV 前缀仍会调用解码器 |
| `wallUs`, `returnUs` | Request to observable answer including frame polling, and time to return from the initial GDScript call. Both exclude `setupUs`. / 请求至结果可见的耗时含逐帧轮询，另计 GDScript 首次返回耗时，两者都不含场景准备 |
| `paired` | Same prompt correct on both adapters, newly correct, newly wrong or wrong on both / 按同题记录都正确、改对、改错和都错 |

All durations are microseconds. Use per-stage sample counts with nearest-rank P50 and P95. At a 60 FPS cap the result may wait for the next frame. Model CPU threads are fixed at four. Speed differences on a particular sequence do not predict frame rate in a rendered game. Repetition and thread-count experiments use separate records.

耗时单位为微秒，分位数按最近秩计算。先看每个阶段实际记录的样本数。模型固定使用 4 个 CPU 线程，60 FPS 上限可能使结果等到下一帧才可见。真实游戏渲染帧率需另测。重复请求和线程数实验各有独立记录。

## Controlled replay / 受控重跑

For an authorized local run, use the pinned Godot 4.8 Windows console executable and approved CPU kit under `.artifacts`. The `--engine` and `--kit` options accept alternate paths to identical files. Each run requires a new output directory.

```sh
python benchmarks/cadence07.py --smoke --out .artifacts/cadence-smoke
python benchmarks/cadence07.py --dev --out .artifacts/cadence-dev
python benchmarks/cadence07.py --check --out .artifacts/cadence-dev
```

Smoke uses eight public prompts without scoring. Development uses the previous 320 cases. Neither needs the third dataset. Reserve `--capture` for an explicitly authorized evaluation after freezing the implementation. The default independent destination is `benchmarks/results/2026-12-14-responsive`. Preserve the first run, including failures. Keep acceptance material out of training and tuning.

冒烟测试只用 8 条公开输入，不计算正确率。开发回归使用上一轮 320 题。两者都不需要本轮独立题集。冻结实现并获准验收后才可用 `--capture`。保留首次结果和失败记录，验收资料不用于训练或调参。
