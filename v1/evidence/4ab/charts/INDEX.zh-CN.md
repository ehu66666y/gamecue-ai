# 八个场景，两种语言

[English](INDEX.md)

![八个场景，两种语言](summary-zh.svg)

两名 AI 作者分别出题，另两个同模型家族的独立会话只看公开输入进行复核。原作者标签用于验收。分歧保留在结果中，不事后改题。

## 首轮、追问和干预

| 组别 | 运行环境 | 首轮 | 首轮动作和目标 | 追问 | 去掉前文 | 删除后仍提议 | 未过门槛 |
|---|---|---:|---:|---:|---:|---:|---|
| A | .NET 10 | 230/256 | 124/144 | 90/96 | 65/96 | 0/112 | reader/exact, reader/falsePreview, reader/requested, reader/wrongPair, port/exact, port/falsePreview, port/wrongPair |
| A | Godot 4.8 | 230/256 | 124/144 | 90/96 | 65/96 | 0/112 | reader/exact, reader/falsePreview, reader/requested, reader/wrongPair, port/exact, port/falsePreview, port/wrongPair |
| A | Unity Mono | 230/256 | 124/144 | 90/96 | 65/96 | 0/112 | reader/exact, reader/falsePreview, reader/requested, reader/wrongPair, port/exact, port/falsePreview, port/wrongPair |
| B | .NET 10 | 244/256 | 134/144 | 93/96 | 55/96 | 1/112 | reader/missing, reader/requested, reader/wrongPair |
| B | Godot 4.8 | 244/256 | 134/144 | 93/96 | 55/96 | 1/112 | reader/missing, reader/p95, reader/requested, reader/wrongPair |
| B | Unity Mono | 244/256 | 134/144 | 93/96 | 55/96 | 1/112 | reader/missing, reader/p95, reader/requested, reader/wrongPair |

“去掉前文”复用相同追问和答案，观察模型在失去上下文时的变化。部分指代已无法唯一解析，因此这列只做对照，不计入正式样本量。

## 延迟，单位为毫秒

| 组别 | 运行环境 | 初始化 | 第一次调用 | P50 | P95 | P99 | 预热后 P95 | 追问 P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | .NET 10 | 117.2603 | 5.9150 | 0.2420 | 0.6732 | 1.1874 | 0.5856 | 0.5726 |
| A | Godot 4.8 | 65.8330 | 1.2250 | 0.5630 | 0.9460 | 1.2250 | 1.0290 | 1.0430 |
| A | Unity Mono | 144.2346 | 9.6111 | 0.2915 | 0.8975 | 2.2450 | 0.8900 | 0.7937 |
| B | .NET 10 | 116.5894 | 3.6691 | 0.2851 | 0.8233 | 1.2194 | 0.6457 | 0.6575 |
| B | Godot 4.8 | 64.1880 | 0.7830 | 0.5610 | 1.0700 | 1.2930 | 1.0580 | 1.2310 |
| B | Unity Mono | 148.2045 | 7.9225 | 0.3415 | 1.2504 | 2.1983 | 0.9309 | 0.8109 |

Unity Mono 只使用 Unity 2022.3 附带的编译器和运行时，未启动编辑器或原生玩家包。这些数字不计引擎启动、渲染、麦克风、网络和物理执行。

## 原始数据

[按场景、语言和类型分组](groups.csv) · [微秒计时](timing.csv) · [宿主调度](schedules.csv)

封存清单 SHA-256

    7c1967efd962470634a6cac045bde2ec63530f447e72050da4a1578455385e6d
