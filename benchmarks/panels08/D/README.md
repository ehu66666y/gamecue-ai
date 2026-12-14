# 转移评测 D · Transfer D

## 中文

这是一组由独立 AI 会话编写的合成数据。四个虚构场景中，两处模拟只读生产环境回放，另两处是原创游戏。没有采集真实生产数据或玩家记录。所有交互均发生在虚拟场景内。场景和可用操作先于话语冻结。作者仅参考了 C 版的格式校验器和配额，未读取旧样本、引擎代码或模型输出，也未运行候选系统。

每个场景含独立编写的 32 条中文和 32 条英文话语。两种语言不作逐句翻译。每行从独立状态开始，唯一可能继承的上下文是第四列给出的操作。该列为空时没有预先提供的操作。文件使用 UTF-8，全部 256 行以同一随机顺序保存。

独立复核时只提供 `worlds.json`、`masked.json` 和判定规则。盲评文件恰好保留完整记录的前四列，依次为场景标识、语言、话语和预先提供的操作。保留原顺序提交独立判断，完成前不要查看其余文件。此处记录的是作者的首次封存，独立复核尚未计入。

判定时先看说话者最终是否要求当前执行。明确撤回优先于之前的请求，明确改口以最后的选择为准。转述、假设、真问题和闲聊均不执行。已给出操作时可以只选目标。明确点名却不支持该操作的对象不能换成别的对象。缺少必要信息或指代不唯一时应追问。只有明确可行的请求才记录操作和对象。空间比较只考虑支持该操作的对象。通常按执行者的距离比较，明确说到“我”时按玩家距离比较。横坐标从左至右递增，忽略朝向。

运行 `python -B build.py --check` 可离线核验格式、各场景各语言配额、配对有效性、去重、文件校验值和盲评投影。封存前复算了所有空间选择，并检查了全部话语的句式。去重时先作 NFKC 规范化、大小写折叠，再仅保留字母和数字。对照先前 14,062 个归一化 SHA-256 指纹，交集为零。此项比较在封存前完成，本目录不含历史文本。

## English

A separate AI session authored four synthetic environments. Two simulate a read-only replay. No live production or player data was collected. Two are game settings. All actions are virtual. The author froze the worlds and their available actions before writing any utterances. Only the C format checker, its quotas and a list of historical digests were used. The author did not inspect prior utterances, engine sources or predictions, and ran no candidate system.

Each world contributes 32 independently written Chinese turns and 32 independently written English turns. There are no parallel translations. Each row starts fresh. The sole carry-over is the offered action in column four, with an empty string meaning no offer. Both UTF-8 arrays use the same shuffled order of 256 rows.

Give an independent rater only `worlds.json`, `masked.json` and the decision rules. The masked file contains exactly the first four fields of each full record, in order — world ID, language, utterance and offered action. Keep the row order and finish the independent decisions before opening the remaining files. This is the author's initial seal, prior to independent review.

Judge whether the speaker ends by requesting an action now. An explicit withdrawal cancels an earlier request. For a clear correction, use the final selection. Reports, hypotheticals, genuine questions and unrelated conversation require no action. An offer allows a target-only response. Never substitute an eligible item for an explicitly named ineligible one. Seek clarification for an unsupported, missing or ambiguous choice. Record an action and target only for a definite, feasible request. Rank spatial references over eligible items only. Use actor distance by default, player distance for an explicit reference to the speaker, and increasing horizontal coordinates from left to right. Ignore alignment.

Run `python -B build.py --check` offline to verify shape, per-world and per-language quotas, action eligibility, distinctness, file seals and exact projection. Before sealing, the author recomputed all spatial choices and screened for repeated sentence patterns. Text comparison uses NFKC normalization, case folding and alphanumeric filtering, then SHA-256 of UTF-8 bytes. A separate pre-seal comparison against 14,062 historical digests found zero overlaps. No historical utterances are present.

## 封存记录 · Seals

| File | UTC | SHA-256 |
| --- | --- | --- |
| worlds.json | 2026-12-14T15:42:57.734335+00:00 | `5b27b6e0ffafbd215844ff2d7dd3753f640d89bf4efdc56316d1319a4717eb7c` |
| cases.json | 2026-12-14T15:46:27.517429+00:00 | `c87a51cbdd71be0657ff80cf323a4cd5a84ea733fe203f626b74ff5a2e99e985` |
| masked.json | 2026-12-14T15:46:27.517429+00:00 | `73fb648e0c5804bdb965fa6d6105e836c59de7a42124f102c78a9ca3956db82f` |

历史指纹清单的 SHA-256 / Historical digest list SHA-256

`e8ca1ea59f103a38dc61a9868c9a072a97083d6db54e937da9e0028bec8058c9`
