# GameCue AI · 0.9 协作实验室

[English](README.md)　[当前稳定版 v0.8.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0)　[接入 Skill](../../skills/gamecue-integrate/SKILL.md)　[大模型复核 Skill](../../skills/gamecue-review/SKILL.md)

两名同伴都想摘同一个果子。一个亲眼见过，另一个只听见动静。谁有资格提议，谁能开始，玩家临时反悔又会怎样？

**玻璃温室是刻意简化的教学游戏。** 它帮你理解接线，只有两个视角和一个共享目标。你可以单独取用线索记录、观察调度、动作仲裁或离线指令读取器。下面另列复杂场景验证和失败案例。0.9 仍在实验阶段，未达到公开的语言验收目标。

[![玻璃温室里两名同伴的操作被及时叫停，点击查看玩法](images/zh-stop.png)](glasshouse/README.md#玻璃温室)

## 选一个入口

| 你想做的事 | 从哪里开始 |
| --- | --- |
| 看见一次叫停 | [运行温室](glasshouse/README.md#玻璃温室)。按 H 交换线索、B 升帘、V 预览、C 确认，再按 Esc 抢在篮子到达前叫停。Z 切换语言。 |
| 换成自己的道具和台词 | [离线开发包](kit/README.zh-CN.md)。编辑一个 JSON 文件，用 .NET、Godot 或 Unity Mono 检查意图、目标、撤销和读句耗时。 |
| 接入多个角色 | [线索](evidence/README.md#角色线索记录)只告诉同伴去哪看。[观察预算](budget/README.zh-CN.md)决定何时看。[物品占用](claims/README.zh-CN.md)只允许一人获得当次操作权。 |
| 用更强的模型复核 | [稳定版接入规范](../../skills/gamecue-review/SKILL.md)覆盖本机、局域网和兼容 API。默认关闭。这里的教学游戏不需要模型，下列读句时延也不含大模型。 |

在仓库根目录执行。第一条生成可独立使用的开发包。第二条需要已安装的 Godot 4.8 控制台程序，运行温室检查并在 `.artifacts/coop09-glasshouse/project` 生成可打开的项目。

```powershell
python -I -B -S experiments/coop09/kit/build.py --out .artifacts/reader-lab
python -B experiments/coop09/glasshouse_demo.py --engine $engine --check
```

## 数据增加后，哪里最先出问题？

[![在 128 件物品中直接截断会漏掉目标。工具筛选保留了原始结果。](density/tools.zh-CN.svg)](density/README.zh-CN.md)

| 要回答的问题 | 实测范围和限制 |
| --- | --- |
| 同一房间有别的工具怎么办？ | [按权限选出候选](density/README.zh-CN.md)。128 件物品和 4,096 个公开名称下，Godot 的读句 P95 从 4.442 降到 0.833 毫秒。122 件新增物品也能执行当前动作时为 4.267 毫秒，不能靠截断追求速度。 |
| 同名同位置能区分吗？ | [竞争物品对照](density/RIVALS.md)。除内部 ID 外无法区分的副本同时出现时，三个运行端都没有发出预览。可让玩家再次指认。 |
| 被挡住还能拿吗？ | [Godot 三维分拣阁楼](visibility/README.zh-CN.md)。256 位模拟观察者分批发出 25,686 条射线，2,414 条被挡，926 次写入通过检查。另注入五种故障，检查均能发现。 |
| 一次改变大量数据呢？ | [货单压力测试](crowd/README.md)。65,536 条变更，256 个工作台，逐台只看 2–8 条。丢失 17 个回执，未观察到过期或重复写入。 |
| 全体同时要求重新观察呢？ | [六帧调度实验](budget/bursts/README.zh-CN.md)。1,984 个未取消请求按期完成。Godot P99 从 24.828 降至 4.174 毫秒，P95 从 2.114 升至 3.598 毫秒，峰值一帧 43 次。 |

## 快速回答与正确执行分别验收

[三轮转移测试](routing/README.zh-CN.md)使用不同的中英文虚构场景。最新一轮 [J](reference/holdout/README.zh-CN.md) 在 256 条首次输入中答对 **233 条（91.0%）**，仍低于 244 条目标。32 条叫停全部识别，也有两次误叫停。129 次预览里 127 次正确，另有一次选错目标、一次误把陈述当命令。语言实验没有执行动作。

两个 int8 分类器合计 149,022 字节。J 中本机 .NET、Godot 和 Unity Mono 的首答 P95 分别为 0.232、1.068 和 0.417 毫秒。[预热试验](kit/startup/README.md)单列冷启动成本。[复核入口](CHECKS.md)和[错题明细](reference/holdout/misses.csv)供你检查同类风险。CI 核对记录能否重现，实际是否达标另看 `verify_reader.py --require-qualification`。

## 用于具身智能仿真

角色和具身智能体都要从有限观察推断意图，分清亲历与转述，处理目标消失、感知变旧、撤销和结果未知。未来的[具身智能方向](../../docs/EMBODIED.zh-CN.md)可独立发展传感器回放、仿真适配和只读观测分支。此处测试都在软件内运行。真实设备仍须由宿主负责感知、运动规划、独立停止和安全约束。没有测试手机、实体机器人或 Unity Play Mode / IL2CPP。

作者 [LSM](https://github.com/ehu66666y) · [Apache-2.0](../../LICENSE) · AI 参与测试流程优化、绘图、部分代码、合成用例和复核。合成数据不能代表真人玩家的分布。
