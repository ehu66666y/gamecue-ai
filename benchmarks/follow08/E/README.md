# GameCue AI · Transfer 0.8 E

## 中文

这是一组由 AI 独立编写并标注的合成评测语料。四个游戏场景、角色、对象和台词均为虚构。没有玩家参与，没有使用真实对话、录音、个人资料、实机日志或游戏遥测。中文和英文分开创作，两种语言的行没有翻译对应关系。

先固定四个场景的名称、别名、坐标和可用动作，再编写语句。场景涵盖虚拟矿晶观察、发光池生物图鉴、插画解谜与弹球回放。所有操作都限于游戏中的预览，不会控制设备或执行现实操作。

每行是一个独立回合。输入仅含场景、语言、这句原话和当前提议的动作。空字符串表示没有提议。没有上一轮目标、指针位置或视线信息。距离一般以场景助手为起点，明确说“离我”时改用玩家距离。只在支持该动作的对象中比较位置，横坐标从左向右递增。改口以最后一个明确选择为准。

每个场景每种语言各 32 句，共 256 句，其中 128 句带动作提议。预期结果包括 144 次预览、32 次取消、24 次澄清和 56 次不处理。四类结果是作者标注。语料没有用于估计真实玩家的用语频率或准确率。

## English

An AI author wrote and labeled these synthetic utterances independently in Chinese and English. All four game settings and their characters are fictional. No players participated. The author used no real conversations, audio, personal records, gameplay logs or telemetry. The two languages have no row-by-row translation alignment.

The author fixed the worlds before writing any utterances. The games cover virtual crystal inspection, a glowing pond bestiary, illustrated puzzle panels and pinball replays. Actions refer only to previews in these simulations. They have no real-world effects.

Treat each row as a fresh turn. The available context consists of the world, language, utterance and optional offered action. An empty offer means no pending action. There is no previous target, cursor position or gaze signal. Compare only eligible items. Distances are relative to the assistant unless the speaker asks for player distance. Horizontal values increase from left to right. A clear final correction supersedes an earlier choice.

Each world contributes 32 utterances per language, for 256 in total. Exactly 128 have an offer. The reference routes comprise 144 previews, 32 cancellations, 24 clarification requests and 56 turns requiring no response. These counts describe the labels. They do not measure real player behavior or accuracy.

## 文件与校验 / Files and verification

| 文件 / File | 用途 / Purpose |
| --- | --- |
| `worlds.json` | 固定场景和可用动作 / Frozen worlds and allowed actions |
| `masked.json` | 四个输入字段 / World ID, language, utterance, offered verb ID |
| `cases.json` | 原输入及四个标注字段 / Inputs followed by route, verb ID, target ID and group |
| `build.py` | 本地只读检查，包括遮蔽版的哈希 / Read-only local audit including the masked file digest |
| `lock.json` | 计数及场景、标注、说明、检查程序的哈希 / Counts and digests for worlds, cases, this document and the checker |

合并后只打乱一次行序。遮蔽版保留同序的前四个字段。冻结前按 NFKC、大小写折叠和仅保留字母数字进行归一化。256 句互不重复，与提供的 15,016 条旧语句哈希无交集。

The combined rows were shuffled once. The mask preserves their order and first four fields. After NFKC normalization, case folding and retention of alphanumeric characters only, all 256 utterances were distinct. Their UTF-8 SHA-256 digests had no overlap with the supplied list of 15,016 past digests.

在本目录验证冻结文件 / Verify the frozen files from this directory.

```text
python -I -B build.py --check
```

校验程序不读取旧语料，不运行游戏或推理引擎。它验证文件一致性、字段和配额。旧哈希比对在冻结前完成。

The checker verifies file integrity, schema and quotas without loading any prior corpus or running a game or inference engine. The past-digest comparison was performed separately before sealing.
