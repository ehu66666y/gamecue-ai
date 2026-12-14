# Public scene metadata | 公开场景元数据

## English

Codex, acting as a synthetic scene designer, authored this optional developer vocabulary in a separate blinded pass. The only scene source was `S/worlds.json`. Both language labels were read together. The scene reference guide and C# grammar supplied format limits. No private requests, answer keys, other panels or prediction results were used.

The 6 scenes contain 24 items in source order. Each language has 93 feature groups. Chinese has 455 alias entries and English has 436. Counting each term once per scene after case folding gives 351 Chinese and 342 English terms. Repeated groups preserve shared evidence. Each pair of group lists follows the same property order. Alias lists are idiomatic and may differ in length.

Coordinates are zero-based, with X increasing right and Y increasing down. A single row uses Y = 0. The coordinates describe only the public layout. Associated objects contribute names without positional wording. Color terms describe the main color. A colored detail uses a compound name. Ordinary synonyms and broader categories refer only to visible or explicitly stated traits and uses.

This is a finite, authored vocabulary for static synthetic observations. Coverage depends on the author’s wording, scene context and the host grammar. It provides no evidence about hidden state, subsequent movement, recognition from raw images, or performance on natural user speech. No evaluation was run during authoring.

## 简体中文

本文件由 Codex 以合成场景设计者身份独立盲编，供开发者按需使用。唯一的场景来源是 `S/worlds.json`，编写时对照了中英文公开标签。场景指引和 C# 语法仅用于核对格式限制。编写时未使用私有请求、答案、其他分组数据或模型预测。

共 6 个场景、24 件物品，场景和物品均沿用原顺序。每种语言各有 93 组属性，中文 455 个别名条目，英文 436 个。按场景分别忽略大小写去重后，中文共 351 个词条，英文共 342 个。相同特征复用同一组词。中英文属性顺序对应，组内用词遵循各自语言习惯，数量可能不同。

坐标从零开始，X 向右递增，Y 向下递增。单排场景的 Y 为 0。位置只写入坐标，关联物件仅保留名称。单独的颜色词描述物品主色，局部颜色与对应细节合写。近义词和上位词仅概括可见或标签明示的特征与用途。

词表针对静态合成场景手工选词，覆盖范围受措辞、场景语境和宿主语法限制。它无法证明系统掌握了隐藏状态、后续移动、原始图像识别能力或真实用户表达。编写期间未进行效果评测。

## SHA-256

- `S/worlds.json`  `f7d44af9a1ae30b2a58a134241d763add0a4b397bb65c6dbb24b477c2a177c56`
- `layout/layout.json`  `5852e5eb2f55135e661d93f45d464dc5f7dfe459d4477ea5e9eea7559ab44a70`
