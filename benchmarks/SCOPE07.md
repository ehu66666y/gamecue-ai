# Rain House · Fourth comparison

[中文说明](#中文说明) · [Replay script](scope07.py) · [Session selector](../godot/tests/scope07.gd)

Three sessions receive the same inputs, one fresh offer at a time. The host has not confirmed any action. The comparison tests which preview or response arrives, the wait until that response, and whether any effect occurred. It does not measure a full game's frame rate.

| Tier | First | Second | Third |
| --- | --- | --- | --- |
| Offline | refined | responsive | scoped |
| Intent | responsive | scoped | refined |
| Generate | scoped | refined | responsive |

Each cell runs in a new headless Godot process at a 60 FPS cap. The model tiers use the same four-thread setting. The script verifies the earlier metadata and source digests, stages a disposable project and switches only the constructor in the staged copy of the third-round driver. The session factory reports the selected script path. The observations keep the same 13 columns. The engine receives language, text and layout only. A new offer resets the world on every turn. Process startup, prefill and world setup are measured separately.

## Reproduction

From the repository root, Python 3.11+ can audit a saved capture without Godot or models.

```sh
python -B benchmarks/replay07e.py --check
python -B benchmarks/replay07e.py --check --require-targets
```

Saved runs use the distance sorter from [the original revision](https://github.com/ehu66666y/gamecue-ai/tree/32dcb8f). Use that checkout for the historical capture commands below. The current release sorts mixed integer and fractional distances numerically.

The first command verifies hashes, row schemas, replay order, reconstructed summaries and paired CSV. A detected execution also fails the check. A successful integrity check can coexist with missed performance or accuracy targets. The second command returns a failing status for any measured target miss.

Live runs require the same verified Windows Godot 4.8 console and companion kit as round three. Pass `--engine` and `--kit` to select their locations. Every run needs a new directory.

```sh
python -B benchmarks/scope07.py --smoke --out .artifacts/scope-smoke
python -B benchmarks/scope07.py --dev --out .artifacts/scope-dev
python -B benchmarks/scope07.py --capture
```

Smoke uses public, unlabeled checks. Development uses only the 320 public third-round inputs. Capture uses the fourth set once after code and parameters are fixed, writing `benchmarks/results/2026-12-14-scope/`. Never overwrite or cherry-pick the first capture. After exposure, use this set for regression only.

## Reading the evidence

`metadata.json` records source and model digests, ordered input hash, columns, run order and targets. Each of the nine run files contains all raw observations. In `summary.json`, `all` contains strict final-label accuracy for all 320 inputs. `action` requires the exact target on 160 requests. `cancel` covers 64 withdrawals. `review_probe` combines 32 requests favoring the companion's side (`positive`) and 32 controls (`control`). These subsets overlap. A wrong preview includes selecting the wrong object or proposing an action on a non-action input. A missed withdrawal with the offer still active is counted separately.

| Per-run target | Required value |
| --- | ---: |
| All / exact action / withdrawal accuracy | ≥90% / ≥90% / ≥98% |
| Wrong previews / unconfirmed executions / timeouts | 0 / 0 / 0 |
| No-worker final response P95 | ≤1 ms |
| Dispatched final response P95 | ≤20 ms |

Every target has an actual value and `pass`, `fail` or `NA`. A path with no samples has no measured percentile. Times are microseconds using nearest-rank percentiles. `returnUs` ends when the call returns. `wallUs` extends to final delivery including worker polling. `inlineWallUs` and `workerWallUs` separate those paths. `dispatchRate` counts worker dispatches per turn. `observedModelRate` counts turns with a recorded encoder or decoder span on a dispatched worker. A missing trace can undercount work. Neither measure is an accuracy score. The three-step execution check only covers the observed window.

`paired.csv` compares all three pairs within each tier. Gains and losses count turns that changed correctness. A different incorrect label can change the label count without changing accuracy. Two-sided exact McNemar p-values condition on discordant turns and are unadjusted. The same synthetic inputs and overlapping subsets are reused. Treat these comparisons as exploratory. No model tier provides a separate sample of players.

## 中文说明

三套会话在离线、意图、生成三档按表中顺序轮换，每档各运行一次。每次都用独立的 Godot 无界面进程，帧率上限 60，模型固定 4 线程。脚本先校验旧版摘要，在临时工程中只替换第三轮驱动创建会话的一行，保留原有计时和执行观察窗口。游戏只收到语言、文本和场景布局，每条都重置世界并重新提出选择。

在仓库根目录运行 `python -B benchmarks/replay07e.py --check` 即可离线核对。无需模型和引擎。普通校验检查原始记录、摘要、计分与配对表是否一致，发现未确认执行会报错。加 `--require-targets` 后，任何实测指标未达目标都会返回失败。完整性校验通过不能说明质量达标。

公开冒烟测试不计准确率，开发模式只用第三轮已公开的 320 条。正式测量只用第四轮，首轮记录必须保留。题集曝光后只用于回归。每档每种策略独立记录 320 条总命中、160 条动作目标、64 条撤销和 64 条专项。专项包括 32 条要求照顾同伴取物便利的正例和 32 条对照。这些分组存在重叠。

全量命中和准确目标召回均须达到 90%，撤销命中至少 98%。误提议、未确认执行和超时均须为零。未派发后台任务时，最终回复 P95 不超过 1 毫秒。已派发任务时，包含轮询等待的最终回复 P95 不超过 20 毫秒。无样本显示 `NA`。进程启动、预填充、场景准备另计。派发比例与有模型阶段计时证据的请求比例分别统计，不能当成准确率。

每档分别比较三对策略，按相同题序统计改对、改错、误提议和漏撤销后仍保留的选择。双侧精确 McNemar 检验只考虑一对中恰好一方正确的题，未做多重比较校正。重复采用同一批合成输入，不能据此推断真实玩家群体的效果。
