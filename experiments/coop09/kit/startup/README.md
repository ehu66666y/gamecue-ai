# First request after loading · 第一次输入

[Reader kit](../README.md) · [接入指南](../README.zh-CN.md) · [raw ticks](raw.json) · [per-process results](summary.json) · [J](../../reference/holdout/README.md)

When should a game initialize the reader? We tried eight synthetic phrases during loading, using a throwaway session with its own two items. Only the immutable classifier is shared. Every rehearsal request is invalidated. The player sees no rehearsal preview. Call `ReaderWarmup.Run(head)` or `reader_warmup.gd`'s `run(head)` once if there is time during loading. The kit leaves this off by default.

首次输入可能卡在初始化上。开发包可以在加载时先跑八句虚构请求，使用独立会话和两件道具，每句后都撤销，只共享分类器。默认关闭。**如果玩家已经在等，临时预热会让总等待更长。** 如果本来就有加载界面，可以提前一次性调用。无需每个角色都跑一遍。

| Host | First Ask 首句 · ms | Rehearsal 预热 · ms | Setup through first 总计 · ms | P95 of prompts 2–256 后续 · ms |
| --- | ---: | ---: | ---: | ---: |
| .NET 10 | 30.899 → 0.165 | 30.978 | 46.371 → 46.899 | 0.255 → 0.216 |
| Godot 4.8 | 0.636 → 0.488 | 1.374 | 13.025 → 14.384 | 0.864 → 0.863 |
| Unity 2022.3 Mono | 16.405 → 0.452 | 17.024 | 56.498 → 57.114 | 0.415 → 0.382 |

**How to read the numbers.** Left is cold, right is rehearsed. Each cell is a median over four fresh processes per condition on one Windows desktop. We alternated ABBA BAAB within each host. Each total is computed before taking the median. Timing covers in-process setup, optional rehearsal and the first Ask. It excludes launching the process, compilation, input JSON, rendering, sensors, network and external inference. P95 uses nearest rank within a process. A fresh process can inherit a warm OS file cache. Subsequent P95s were lower in this recording. Four trials per arm are insufficient to establish a sustained improvement.

**如何复核。** 每个运行端按关、开、开、关，开、关、关、开的顺序启动八个新进程。每列是同一条件四次的中位数，总计在每个进程内先相加。后续 P95 在每个进程内按最近秩计算。原始值是时钟刻度，汇总文件以微秒为单位。计时排除进程启动、编译、输入 JSON、渲染、传感器、网络及外部推理。操作系统文件缓存可能仍热。Unity 只运行托管代码。单台 Windows 主机上各四次，无法从中推断其他设备的耗时。

Each run used the **already disclosed** J questions and six removal variants per question. Across 24 processes, 43,008 decisions matched the corresponding frozen host's route, verb, target, reason and two token flags. The one known cross-host reason difference remains. Repeats supply timing evidence only. They do not add unseen examples to the accuracy test.

24 个进程重复公开的 J 组，每个进程 256 句加 1,536 次移除重放。43,008 次判断逐一对照各自封存的六个字段，结果相同。原来有一处跨端原因码不同，仍保留。反复播放只测性能，不增加独立样本数。

**Capture history.** The first shared C# probe wrote a literal `unity` label for both C# runtimes. The launcher selected different programs, but the report could not check the inner label independently. The kit now sets the name at compile time, uses distinct output names and validates both. All 24 trials above were rerun with the repaired kit. H, I and J retain the original launcher-selected records.

早期共用的 C# 探针在两个运行端内部都写了 `unity`。外层分别启动了 .NET 和 Mono。开发包改为编译时标出运行端，写入各自的文件并双重校验。上表只使用修正后重跑的 24 个进程。历史 H、I、J 仍保留按启动程序区分的原记录。

## Reproduce from the repository root · 从仓库根目录复现

```powershell
# Check saved receipts, order, input hashes and medians without rebuilding
python -I -S -B experiments/coop09/kit/startup.py --check

# Use an unused directory name and set $engine and $editor as in CHECKS.md
python -I -S -B experiments/coop09/kit/build.py --out .artifacts/timing/kit.zip
python -I -S -B experiments/coop09/kit/startup.py --kit .artifacts/timing/kit.zip --engine $engine --editor $editor --out .artifacts/timing/trials
```

The second command pair rebuilds and runs the reader, including live decision comparisons. [Paths and prerequisites](../../CHECKS.md). The historical [summary](summary.json) is kept separate from new measurements. `--check` 仅复核保存的数据、顺序及摘要。第二组命令才会重新启动三个运行端逐行比对，原记录保留。
