# 八个场景，两种语言

[English](INDEX.md)

![八个场景，两种语言](summary-zh.svg)

两名 AI 作者分别出题，另两个同模型家族的独立会话只看公开输入进行复核。原作者标签用于验收。分歧保留在结果中，不事后改题。

## 首轮、追问和干预

| 组别 | 运行环境 | 首轮 | 首轮动作和目标 | 追问 | 去掉前文 | 删除后仍提议 | 未过门槛 |
|---|---|---:|---:|---:|---:|---:|---|
| A | .NET 10 | 216/256 | 112/144 | 80/96 | 51/96 | 1/112 | reader/exact, reader/missing, reader/requested, reader/wrongPair, port/exact, port/falsePreview |
| A | Godot 4.8 | 216/256 | 112/144 | 80/96 | 51/96 | 1/112 | reader/exact, reader/missing, reader/p95, reader/requested, reader/wrongPair, port/exact, port/falsePreview |
| A | Unity Mono | 216/256 | 112/144 | 80/96 | 51/96 | 1/112 | reader/exact, reader/missing, reader/requested, reader/wrongPair, port/exact, port/falsePreview |
| B | .NET 10 | 227/256 | 118/144 | 86/96 | 46/96 | 1/112 | reader/exact, reader/falsePreview, reader/missing, reader/requested, reader/wrongPair, port/exact, port/wrongPair |
| B | Godot 4.8 | 227/256 | 118/144 | 86/96 | 46/96 | 1/112 | reader/exact, reader/falsePreview, reader/missing, reader/p95, reader/requested, reader/wrongPair, port/exact, port/wrongPair |
| B | Unity Mono | 227/256 | 118/144 | 86/96 | 46/96 | 1/112 | reader/exact, reader/falsePreview, reader/missing, reader/requested, reader/wrongPair, port/exact, port/wrongPair |

“去掉前文”复用相同追问和答案，观察模型在失去上下文时的变化。部分指代已无法唯一解析，因此这列只做对照，不计入正式样本量。

## 延迟，单位为毫秒

| 组别 | 运行环境 | 初始化 | 第一次调用 | P50 | P95 | P99 | 预热后 P95 | 追问 P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | .NET 10 | 138.9580 | 3.4920 | 0.2441 | 0.7220 | 3.0702 | 0.5787 | 0.4714 |
| A | Godot 4.8 | 64.4890 | 0.8530 | 0.5650 | 1.0340 | 1.2720 | 0.9770 | 1.0650 |
| A | Unity Mono | 186.2440 | 4.8719 | 0.2528 | 0.9239 | 3.2329 | 0.8986 | 0.6683 |
| B | .NET 10 | 136.2021 | 5.7821 | 0.2301 | 0.6475 | 2.9824 | 0.7004 | 0.5945 |
| B | Godot 4.8 | 69.2940 | 1.0490 | 0.6400 | 1.1600 | 1.4210 | 1.0880 | 1.0120 |
| B | Unity Mono | 168.8193 | 6.0869 | 0.2429 | 0.9232 | 3.8288 | 0.8739 | 0.8957 |

Unity Mono 只使用 Unity 2022.3 附带的编译器和运行时，未启动编辑器或原生玩家包。这些数字不计引擎启动、渲染、麦克风、网络和物理执行。

## 原始数据

[按场景、语言和类型分组](groups.csv) · [微秒计时](timing.csv) · [宿主调度](schedules.csv)

封存清单 SHA-256

    c5d0e798b1972af565fc62dd182cd56929949d3bdcbb8949c807017ddbe795f6
