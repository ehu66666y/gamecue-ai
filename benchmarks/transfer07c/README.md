# GameCue 0.7 · Transfer C

## 中文

这份冻结评测集检验玩家在陌生游戏场景里用一句话选择动作和对象时，系统能否正确处理指令、改口、撤回和闲聊。每条记录独立，只提供当前世界和可选的待选动作。预览只表示应当提出一个动作与对象组合，不能授权实际执行。

**来源与隔离。** 由独立的 AI 助手编写和复核，全部为合成文本，没有收集玩家对话。先沿用 A 组的格式与配额，写好四个虚构世界并以 SHA-256 固定原始字节，再分别创作中英文用例。两种语言独立撰写，没有逐句翻译。编写期间未查看引擎源码、既有样本内容、答案或成绩，也未运行引擎。除 A 组审计脚本外，旧数据仅由本地程序读取指定文本列，用于排重。

**字段和标注。** `worlds.json` 提供角色称呼、动作别名、对象 ID、代际、显示名、名称、允许的动作、标签和位置。`cases.json` 每行字段依次为世界 ID、语言、玩家原话、待选动作、预期路由、预期动作、预期对象、类别。空字符串表示没有该字段值。只有 `preview` 填写预期动作和对象。

- 提议已给出动作时，玩家可只选对象。改口以最后明确选择为准。
- 先筛出允许该动作的对象，再按位置排序。远近默认相对角色，明确说相对玩家时使用 `player_distance`。最左、最右对应 `horizontal` 的最小、最大值。朝向不参与选择。
- 只有共用名称、缺少可识别对象或对象不支持该动作时，应请求澄清。明确撤回才取消。转述、假设、未来计划和闲聊都不触发动作。

**复核与局限。** 另行检查了明确名称、改口前后对象、可用动作和空间排序。将原话按 NFKC 规范化，再做大小写折叠，仅保留字母及数字，与已有 transfer、holdout、interrupt、命令测试及 scene 和 turn_roles 数据的指定文本列比对。改写冲突句后，组内和跨组均未发现规范化重合。该检查无法排除语义近似。四个小世界、固定配额和单轮对话不能代表真实玩家输入分布，未做独立人类标注或多轮会话评估。数据冻结后请勿用于拟合或调参。

## English

This frozen set tests how a system routes a single player turn in an unfamiliar game. Each row starts from the given world and, optionally, an offered action awaiting a target. A preview proposes an action and object pair. It grants no permission to execute it.

**Authorship and isolation.** An independent AI assistant wrote and reviewed all synthetic turns. No player transcripts were collected. The author used the format and quotas from set A, sealed four fictional worlds by SHA-256 before writing any turns, then composed the Chinese and English independently. The languages are unpaired. The author did not inspect engine source, prior examples, answers or scores, or run the engine. Beyond the set A audit script, access to previous data was limited to a local duplicate check on the specified text columns.

**Data and labels.** `worlds.json` describes actor addresses, action aliases and objects with IDs, generations, labels, names, permitted actions, tags and positions. Each `cases.json` row holds world ID, language, player text, offered action, expected route, expected action, expected object and group, in that order. An empty string means absent. Only `preview` supplies an expected action and object.

- A reply can name just the object when an action is pending. In a correction the last explicit choice wins.
- Rank only objects supporting the action. Use actor distance by default or `player_distance` for explicit player references. Leftmost and rightmost use minimum and maximum `horizontal`. Alignment plays no role.
- A shared name alone, an unidentified target or an unsupported action on that object requires clarification. A clear withdrawal cancels. Reported speech, hypothetical situations, future plans and unrelated remarks do nothing.

**Checks and limits.** Separate checks reviewed explicit names, both choices in corrections, eligibility and spatial rankings. A local pass normalized text with NFKC and case folding, retaining only alphanumeric characters. It compared the designated text fields from earlier transfer, holdout, interrupt, command, scene and turn_roles data. After rewriting a collision, no normalized duplicates remained within the set or across the checked sources. Paraphrases can still overlap. Four small worlds, fixed quotas and one-turn inputs cannot estimate live traffic patterns or multi-turn performance. No independent human annotation was performed. Keep this set out of fitting and tuning.

## 每个世界每种语言的配额 / Quotas per world and language

| Group | Route | 条数 / Rows | 已提议 / With offer |
| --- | --- | ---: | ---: |
| named | preview | 8 | 0 |
| offered | preview | 3 | 3 |
| spatial | preview | 4 | 2 |
| repair | preview | 3 | 2 |
| cancel | cancel | 4 | 4 |
| report | none | 4 | 2 |
| ambiguous | clarify | 3 | 2 |
| aside | none | 3 | 1 |
| **合计 / Total** | | **32** | **16** |

## 只读校验 / Read-only audit

从仓库根目录运行以下命令，使用 Python 标准库核对结构、组内排重、配额和文件哈希。跨组排重及语义复核在冻结前独立完成。

Run from the repository root with the Python standard library to check structure, internal uniqueness, quotas and file hashes. Cross-set comparison and semantic review took place separately before sealing.

```text
python -B benchmarks/transfer07c/build.py --check
```
