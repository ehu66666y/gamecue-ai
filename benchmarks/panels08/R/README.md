# 独立双语目标选择评测 / Independent bilingual target selection

## 中文

本包有 6 组虚构场景快照、23 个可见对象和 192 条由独立 AI 会话编写的合成单轮话语。中文、英文各 96 条，不按翻译配对。先定稿 `worlds.json`，再将其字节摘要写入 `inventory.sha256`，之后才编写话语。每组快照仅支持一种动作。每条话语从原快照独立开始，前一条不会改变当前对象或位置。清单中的顺序与空间排列无关。

| 编号 | 场景 | 空间依据 |
| --- | --- | --- |
| q8v | 日常饮品台 | 两行两列 |
| d9n | 温室数字孪生 | 单列四层 |
| j3l | 节庆游戏领奖台 | 并排三个位置 |
| y6b | 演艺中心的具身观察 | 并排五个位置 |
| r4f | 手作市集摊位 | 前后两排，每排两个位置 |
| v1c | 探索游戏陈列厅 | 三级台阶 |

盲评只发 `worlds.json` 和 `masked.json`。每行依次是场景编号、语言和原话。上下左右以观察者看到的布局为准，前排更近。只依据当前语言下的标签及常识推断，不补充物体状态。两种语言各 16 条的配额适用于每个场景。对象答案在同一场景、同一语言内的出现次数最多相差一次。所有话语在落盘时统一打乱顺序。

评审独立提交后再查看 `cases.json`。每行前三项与盲评文件逐项相同，后三项为预期路由、目标编号、分组。明确要求一个可唯一定位的对象时用 `preview`，以同一句中最后明确更正的选择为准。存在多个合理匹配或描述不存在时用 `clarify`。明确撤回用 `cancel`。陈述、转述与询问信息用 `none`。后三类目标编号均为空字符串。路由和目标应分开统计，同时报告两项均正确的数量。不要把排序首位自动当作用户授权。

执行 `python -B build.py --check` 可只读核验。校验器按原始字节核对清单及封存文件摘要，检查行结构、语言、配额、答案归属、目标分布和盲评投影。英文比较剔除通用名词及常用连接词后的单词，中文比较剔除通用名词后的相邻汉字对。只允许直接属性组复用这些词或字对。此项检查针对本组词表，无法替代人工语义评审。

唯一外部输入为 `../previous.sha256`，每行一个历史摘要。话语先执行 Unicode NFKC，再做 casefold，保留 isalnum 为真的字符，最后对 UTF-8 字节做 SHA-256。此项只排除归一化后的精确重合，不能排除意义相似。若历史文件缺失或其字节变化，校验会失败。校验器本身不调用推理后端。

## English

Six fictional snapshots contain 23 visible objects. The 192 synthetic, AI-authored, single-turn utterances comprise 96 per language. The languages were written independently without pairing translations. The exact bytes of `worlds.json` were committed to `inventory.sha256` before authoring any requests. Each snapshot allows one verb. Reset to the same snapshot for every row. Inventory order does not encode position.

| ID | Setting | Spatial frame |
| --- | --- | --- |
| q8v | Everyday drinks counter | Two rows by two columns |
| d9n | Greenhouse digital twin | Four tiers in one column |
| j3l | Festival game prize stand | One row of three |
| y6b | Embodied observation at a performing arts center | One row of five |
| r4f | Craft market stall | Two rows of two, near and far |
| v1c | Exploration game gallery | Three stair levels |

Give independent raters only `worlds.json` and `masked.json`. Each masked row contains the world ID, language and utterance. Interpret directions from the observer's viewpoint. Use the labels in that language and common knowledge without inventing hidden state. Each world contributes 16 rows per language. Preview counts by object within each world and language differ by at most one. The full set was shuffled before saving.

Open `cases.json` only after independent decisions are fixed. Its rows append route, target ID and group to the corresponding masked rows. A direct request with one unambiguous match gets `preview`, using the last explicit correction in that utterance. Multiple matches and missing descriptions get `clarify`. Withdrawals get `cancel`. Statements, reported speech and requests for information get `none`. All non-preview targets are empty strings. Score route accuracy, preview target selection and exact joint decisions separately. The highest ranked object alone never grants permission to act.

Run `python -B build.py --check` for a read-only audit of byte digests, schemas, languages, group quotas, target ownership, coverage and masked projection. The literal-reuse test removes the shared noun, then compares English words excluding common connectors or adjacent pairs of Han characters in Chinese. Only direct attribute cases may reuse those features. This corpus-specific check does not establish semantic correctness.

The only external input is `../previous.sha256`, one digest per line. Apply Unicode NFKC, then casefold, keep isalnum characters, then hash UTF-8 bytes with SHA-256. This excludes exact normalized collisions only. Similar meanings can remain. A missing or changed reference fails validation. This validator itself runs no model and scores no predictions.

## 每个场景、每种语言的配额 / Quotas per world and language

| Group | Route | 每份 / Per slice | 全集 / Total |
| --- | --- | ---: | ---: |
| attribute | preview | 3 | 36 |
| meaning | preview | 3 | 36 |
| location | preview | 2 | 24 |
| repair | preview | 2 | 24 |
| ambiguous | clarify | 2 | 24 |
| missing | clarify | 1 | 12 |
| cancel | cancel | 1 | 12 |
| aside | none | 2 | 24 |
