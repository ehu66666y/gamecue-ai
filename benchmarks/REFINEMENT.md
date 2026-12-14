# Rain House · 0.7 paired replay / 配对复测

Compare the frozen 0.7 `adaptive` adapter with `refined`. Each tier runs the same ordered prompts in separate Godot processes. The harness receives only language, text and room layout. Its `--legacy` flag selects the earlier **0.7 adaptive** adapter. The older 0.6 baseline remains in the [original study](README.md).

本次对照组是冻结的 0.7 初版，实验组是同版本的改进实现。每个档位分别启动两次 Godot 进程，按相同顺序接收语言、原文和房间布局。预期答案留在 Python 端，只有复算时才参与评分。

## Verify saved evidence / 复核已有记录

From the repository root or the extracted benchmark archive, use Python 3.11+.

```sh
python benchmarks/replay07e.py --check
```

Saved runs use the distance sorter from [the original revision](https://github.com/ehu66666y/gamecue-ai/tree/32dcb8f). Use that checkout for the historical capture commands below. The current release sorts mixed integer and fractional distances numerically.

This reads the sealed 320-case dataset and result files for scoring. It verifies source, configuration, ordered probes and recording digests, recomputes every summary and rejects any unconfirmed execution. It starts no engine or model and writes no results. It checks consistency with the saved record. Confirming machine timings independently takes a separate controlled replay.

命令默认复算 `benchmarks/results/2026-12-14-refinement/` 下的 320 题记录。它核对源码、配置、输入顺序和逐次结果摘要，重算各项统计，发现未经确认的执行就报错。复核不启动模型或引擎，不改写记录。若要独立复现延迟，需在明确记录配置的设备上另测。

## Development / 开发期

Use a trusted source checkout with the pinned local Godot 4.8 Windows console build. Model runs also require the approved CPU kit in `.artifacts/companion06/room`. Supply `--engine` and `--kit` for alternate paths to identical files. Use a fresh output directory per run.

```sh
python benchmarks/refinement.py --smoke --out .artifacts/refinement-smoke
python benchmarks/refinement.py --dev --offline-only --out .artifacts/refinement-dev-offline
python benchmarks/refinement.py --dev --out .artifacts/refinement-dev
python benchmarks/refinement.py --check --out .artifacts/refinement-dev
```

The eight public smoke prompts have no accuracy score. Development reuses the 1,024 earlier cases, so changes informed by them need a separate acceptance set. Only the model-free development run can omit the other tiers.

冒烟测试只用 8 条公开输入，不计算准确率。1,024 条旧题用于迭代回归。凡是根据它们改过的实现，独立验收都要用另封的题集。只有旧题开发模式支持仅运行离线档。

## Independent capture / 独立验收

Only an authorized evaluator should run `python benchmarks/refinement.py --capture` after freezing code and settings. It requires a fresh destination and defaults to the evidence directory above. Preserve the initial run, including failures. Use `--out` for a separately labeled replication. Keep the 320 cases, labels and per-case outcomes out of training, threshold selection and prompt design.

只有获准执行验收的人员才能在代码和设置冻结后运行 `--capture`。保留首次结果和失败记录。另行复现实验时使用新的 `--out` 路径。320 题及其标签、逐题表现均不得用于训练、阈值选择或提示词调整。

## Read the report / 看懂结果

| Field | Interpretation / 含义 |
|---|---|
| `all.correct / all.n` | Exact outcome matches per tier and adapter / 每档每种实现的结果完全匹配率 |
| `all.wrongPreview / all.n` | Incorrect action proposals over all prompts, including wrong targets / 错误提议占全部输入的比例，含目标选错 |
| `stop.correct / stop.n` | Cancellations recognized among expected stops / 要求取消时识别成功的比例 |
| `all.executed` | Execution observed in the harness without confirmation / 测试观察窗口内未经确认的执行次数 |
| `paired` | Both correct, gained, lost or neither correct, counted on matched prompts / 按同一句对照统计都正确、改对、改错、都错 |
| `wallUs` | Request through observable result in microseconds, including host polling / 请求至结果可见的微秒数，含宿主轮询 |
| `returnUs`, `encoderUs`, `decoderUs` | Initial return and observed stage times, each with its own sample count / 调用返回和实际记录到的模型阶段耗时，分别计数 |

The runtime uses four model threads and a 60 FPS headless cap. Percentiles use nearest ranks. Check the sample count before interpreting a worker or decoder percentile. Keep tiers separate and count each distinct prompt once per comparison. A preview does not authorize an action.

模型使用 4 线程，Godot 无头运行上限为 60 FPS。分位数按最近秩计算。解读后台复核或解码耗时前先看样本数。按档位分别比较，同一输入的多次运行不能累加成更多独立题目。预览仍需游戏确认才能执行。
