# 雨夜小屋 · 玩家改口，旧指令还会执行吗？

[English](GROUNDED.md) · [第五轮测试方案](../benchmarks/GROUNDED07.md) · [逐项配对统计](../benchmarks/results/2026-12-14-grounded/paired.csv)

**两端各做了 272 次打断试验，Grounded 都没让旧指令继续生效。** 但在预览阶段，两端都漏判了 96 次撤销中的 9 次。接入游戏时，确认权仍应由游戏掌握。玩家更换目标后，要先给出新预览，再单独确认。

![Godot 与 Unity Mono 的首次离线判断和打断测试结果](grounded.svg)

## 第一遍答对了多少？

事先指定的主要指标是 Godot 离线档首次运行 Grounded 的正确数。结果为 **213/320，正确率 66.6%**。其中行动请求答对 85/160，撤销识别出 58/64。总体和行动两项都没达到 90%，撤销也没达到 98%。每条请求都从一次新的提议开始，房间有两种布局。

| 首次离线运行 | 总体 / 320 | 行动 / 160 | 撤销 / 64 | 错误预览 | P95 耗时 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Godot · Scoped | 203 | 79 | 58 | 12 | 0.733 毫秒 |
| Godot · Rules | 211 | 85 | 56 | 11 | 0.652 毫秒 |
| Godot · Grounded | **213** | **85** | **58** | **11** | **0.660 毫秒** |
| Mono · Scoped | 125 | 47 | 37 | 13 | 0.0604 毫秒 |
| Mono · Grounded | **210** | **83** | **57** | **11** | **0.8537 毫秒** |

表中两次 Grounded 运行各有 11 次错误预览。5 次选错目标，另有 6 次原本不该给出预览，其中 3 次发生在玩家要求撤销时。零错误预览的目标落空。两端都没有未经确认就执行的情况，也没有超时。[同一批 320 条请求中，两端有 16 条判断不同。](../benchmarks/results/2026-12-14-grounded/unity/comparison.json)

与同题的 Godot 离线 Scoped 相比，Grounded 改对 45 条，也把原本正确的 35 条改错。双侧精确 McNemar 检验的 *p* 值为 0.314，未作多重比较校正。Rules 关闭了训练得到的语句角色提示，打开后只多识别出两次撤销。[三个 Godot 配置](../benchmarks/results/2026-12-14-grounded/summary.json)下 Grounded 都答对 213 条，均未调用后台模型，因此无法判断后台耗时是否达到 20 毫秒的目标。

Godot 从提交请求计时到得出判断。Unity 2022.3 的 Windows Mono 只对托管 SDK 的 `Ask` 调用计时。两端计时范围不同，首次运行 Grounded 的 P95 均低于 1 毫秒。[Mono 每种策略各跑三遍](../benchmarks/results/2026-12-14-grounded/unity/summary.json)，重复运行时判断没有变化。本轮未测试 Unity 编辑器、Play 模式、Player、物理系统或 IL2CPP。

## 旧指令失效，是否就听懂了撤销？

[打断测试](../benchmarks/interrupt07/README.md)另有 176 条请求，先全部在已有预览时测试，再把其中 96 条撤销放到确认之后重测。每端每种策略共跑 272 次。即使旧行动已经停止，也要明确识别为撤销，才计入撤销正确数。

| [打断结果](../benchmarks/results/2026-12-14-grounded/interruptions/summary.json) | 旧指令生效 / 272 | 预览时识别撤销 / 96 | 确认后识别撤销 / 96 | 中性请求通过 / 48 | 换目标通过 / 32 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Godot · Scoped | 73 | 86 | 76 | 4 | 29 |
| Godot · Grounded | **0** | 87 | 87 | 48 | 30 |
| Mono · Scoped | 35 | 60 | 61 | 47 | 21 |
| Mono · Grounded | **0** | 87 | 89 | 48 | 30 |

Grounded 拒绝了所有针对旧指令的确认。两端在两个阶段的撤销识别率都低于 98%。Godot 在打断后继续观察 240 个模拟步，检查位移、背包和火炉状态。Mono 检查确认与结算回调。换目标时，必须给出新预览并重新确认才能执行。

## 数据来源与局限

两组请求均由 AI 编写，没有真人玩家参加。[主测试集](../benchmarks/holdout07e/README.md)的中英文各 160 条，分别创作。随后进行的[独立盲审](../benchmarks/holdout07e/audit/summary.json)与原标注在 320 条上全部一致，同时指出 3 条有歧义。即使把这 3 条全部改判，正确率最多变化 0.94 个百分点。题型比例由测试方案指定，无法据此估计真实玩家遇到错误的频率。

主要实现封存在 `ac129a0`。Godot 采集结束后，首次 Mono Scoped 基线遇到一条没有配音的未知闲聊记录，校验器在保存分数前中止了采集。`90eb0a9` 只修正了校验器。随后重跑全部六次托管测试和打断测试，输入、策略、预期标注和计分方法均未改变。实测记录保存在 `7eae6a1`。

## 离线复算

使用 Python 3.11 或更高版本，在仓库根目录或解压后的 Benchmarks 包中运行。Fit 包不含评测题集。以下命令复算已保存的结果，无需加载模型或启动引擎。

```sh
python benchmarks/holdout07e/build.py --check
python benchmarks/holdout07e/audit/recompute.py
python benchmarks/interrupt07/build.py --check
python benchmarks/replay07e.py --check
python benchmarks/grounded_chart.py --check
```

[历史复验脚本](../benchmarks/GROUNDED07.md#replay-the-saved-runs)会核对 SHA-256 摘要，在临时目录中还原当时的界面和 SDK 源码，再用原校验器复算前五轮结果，包括 Godot、Unity Mono、打断和重复请求。结果只代表当时的版本。

运行 `python benchmarks/replay07e.py --check --require-targets` 还会检查原定目标。Grounded 和打断测试均有未达标项，因此这条命令会返回失败。
