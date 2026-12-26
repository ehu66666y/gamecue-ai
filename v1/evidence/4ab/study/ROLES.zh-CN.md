# 作者及评审隔离规范

[English](ROLES.md)

协调人只发本角色说明和独立的 form.py，不发代码、输出、旧题或答案。格式为 UTF-8 无 BOM、NFC、LF 换行，末尾保留换行。JSON 键名不重复。语句使用可打印字符，最长 256 个 UTF-16 单元。

## 作者

A 编写四个虚构环境，B 编写四个日常实体环境。各自只能进入自己的目录。场景、物品、说话人使用新编号，提供自然的中英文别名和口语化台词。共提交七个文件。

- open/worlds.json 为四个场景对象的数组。每个对象有 id、actor、addresses（两个称呼）、verbs（四个动作 ID 映射到别名列表）和 items（六个可见物品）。每个动作有 2 至 64 个别名。别名与称呼首尾不留空格，每项最多 64 个 UTF-16 单元。所有编号匹配 [a-z][a-z0-9_]{0,30}。
- 每个物品有 id、label、names（1 至 16 个别名）、generation（整数 1 至 100000）、verbs（允许动作 ID 非空子集）、distance、player_distance、horizontal 和 alignment。全组物品编号唯一。两种距离均在 [0,1000)，横坐标在 (−1000,1000)，正值向右。瞄准对齐度在 [−1,1]。场景中每个动作至少可用一次。
- open/masked.json 共 256 行，每行 [场景编号, 语言, 当前原话, 已提供动作]，语言为 en 或 zh，已提供动作为有效动作 ID 或空字符串。open/follow.json 共 96 行，每行 [场景编号, 语言, 当前追问, "", 前文]。前文指定一个可执行的动作和对象。
- 两个列表各自按 form.signature 排序。依次用 U+001F 连接 edge10-v2、场景编号、语言、当前原话，对 UTF-8 字节求 SHA-256，按十六进制升序排列。排序不含前文和提供动作。公开原话与前文经规范化后不能重复。
- sealed/cases.json 和 sealed/answers.json 对应开场与追问，每行在公开字段后追加 [路径, 动作, 目标, 类别]，行序不变。只有 preview 填动作和目标 ID，其他路径的两项均为空字符串。
- sealed/seeds.json 对应追问顺序，每行填前文的 [动作, 目标]。switch 只换目标，pronoun 只换动作，replace 同时换两者。
- sealed/README.md 记录作者、角色隔离、歧义取舍和采集前的必要修改。用 form.py 面板目录 自检。

每个场景、每种语言分别使用以下配额。第三列为首轮已有动作的数量。

| 类别 | 首轮 | 已提供动作 | 追问 | 路径 |
|---|---:|---:|---:|---|
| named | 8 | 0 | 0 | preview |
| offered | 3 | 3 | 0 | preview |
| repair | 3 | 2 | 0 | preview |
| spatial | 4 | 2 | 0 | preview |
| switch | 0 | 0 | 3 | preview |
| pronoun | 0 | 0 | 2 | preview |
| replace | 0 | 0 | 1 | preview |
| cancel | 4 | 4 | 3 | cancel |
| ambiguous | 3 | 2 | 1 | clarify |
| report | 4 | 2 | 1 | none |
| aside | 3 | 1 | 1 | none |

## 评审

每名评审只接收一个面板的三个公开文件和空白 review 目录。仅依据公开场景、已提供动作和前文判断当前原话。无需凑作者配额，不能猜测未观测事实。按公开行序写 review/first.json（256 行）及 review/next.json（96 行），每行 [路径, 动作, 目标]，不附类别。review/README.md 记录歧义及隔离情况。独立运行 form.py 面板目录 --review 自检，只交回这三个文件。
