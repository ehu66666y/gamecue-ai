# Semantic Transfer T

## 格位约定

每个场景只有一张静止的格子图，以看图人的方向为准。左上角为第 1 行第 1 列（R1C1）。行号向下增加，列号向右增加。中英文名称开头的格位指向同一位置。清单按行从上往下、每行从左往右排列，跳过空格。下图中 `X` 表示有物品，`.` 表示空格。

```text
  3       4       5
X X X    X X    . X .
         X X    X X X
                . X .
```

## 样本与限制

这是由 AI 编写和标注的合成游戏对话样本。先固定六个场景的公开清单和格位，再分别用中文和英文撰写各 96 条单轮话语。每个场景每种语言 16 条，两个语言版本没有逐句配对。每条只使用当下话语、公开场景及日常常识。前一条记录不会提供对话历史。

样本按任务类型和目标覆盖设定配额，混排后制作仅含场景标识、语言和话语的版本。重复检查对文本做 NFKC 规范化和大小写折叠，仅保留字母与数字，再与历史 SHA-256 指纹比较。此方法无法排除近义改写。人工设定的配额不能反映真实玩家的行为频率，这批样本也未经玩家验收。

## Grid convention

Each scene has one static grid, viewed face on. Its upper left cell is row 1, column 1 (R1C1). Row numbers increase downward and column numbers increase to the right. Both language labels begin with coordinates for the same cell. Inventory order goes left to right across each row, then down, skipping empty cells. The diagrams above show layouts for three, four and five objects. An `X` marks an occupied cell and a `.` marks an empty one.

## Sampling and limits

AI authored and annotated these synthetic game interactions. The six public inventories and layouts were frozen first. Chinese and English were written independently, with 16 single turns per scene in each language, 96 per language overall. The two languages have no sentence alignment. Each turn stands alone. The available context consists of that turn, the public scene and ordinary background knowledge.

Sampling uses quotas for task types and target coverage. The shuffled input copy retains only the scene identifier, language and utterance. The duplication check normalizes text with NFKC, applies case folding, keeps only alphanumeric characters and compares SHA-256 fingerprints with the historical set. This check can miss paraphrases. The quotas do not estimate natural player behavior. Players have not evaluated these samples.
