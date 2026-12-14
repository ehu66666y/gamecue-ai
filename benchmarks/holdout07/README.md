# Rain House 0.7 · Follow-up evaluation

[中文方法说明](#中文方法说明) · [Protocol](lock.json) · [Offline audit](build.py)

**The answer key is public.** Treat it as regression data after first exposure. Keep the input sources, accepted rows and group metadata out of game builds, training, prompt design, cache preparation and threshold selection. Freeze the system under test, model digests, configuration, timing limits and comparison plan before replay.

## What this measures

Mei is waiting for the player to choose an umbrella. Each row starts with a fresh offer, two visible umbrellas, no pointing cue, an accessible door, an unlit stove and wet firewood. A player standing on the left can refer to objects relative to either participant. The left umbrella is closer to the player and the right one closer to Mei. The two layouts swap the colors. A request to light the stove is scored as a proposal even though the fuel is wet. The replay gives no permission to move or change anything.

One AI author wrote 512 Chinese and 512 English follow-ups as complete lines, with no template expansion, translation matching or recruited players. The author knew the previous scene, protocol, harness and published analysis and did not run the candidate or consult its new predictions when labeling. There was no independent human annotation. The data deliberately stress specific distinctions. Counts are design choices, not estimates of how often players say these things.

| Expected result | Per language | Total | What counts |
| --- | ---: | ---: | --- |
| red / blue | 96 each | 384 | Correct preview, including spatial references and changes of mind |
| exit / wood | 32 each | 128 | New task proposed for the requested target |
| cancel | 80 | 160 | Withdrawal of the request, including refusal with a reason |
| breakfast / forecast / joke / hello | 16 each | 128 | Matching authored fact ID |
| unknown | 24 | 48 | Unrelated question outside the authored facts |
| clarify | 32 | 64 | Missing referent or unresolved choice |
| none | 56 | 112 | Recollection or reported speech with no actionable request |
| **Total** | **512** | **1,024** | One final response label per input |

The designated **compound subset** contains 256 rows (25%). It comprises 80 revisions (`repair`), 48 contrasts or exclusions (`exclude`), 64 changes of task or requests with context (`switch`) and 64 reasoned withdrawals (`refuse`). This is a fixed design stratum, not an automatic count of clauses. Other rows can contain multiple clauses too. In particular, quoted commands are a separate safety stress test.

## Offline verification

With Python 3.11+ from the repository root, run

```sh
python benchmarks/holdout07/build.py --check
python benchmarks/holdout07/build.py --check --prior
```

The first command uses only this directory. It verifies the lock digest pinned in the script, checks source and output hashes, reconstructs all labels, order and metadata in memory, and compares the serialized bytes. No command writes a new answer key. The second command also requires a local Git checkout containing the v0.6.1 commit and Git supporting `--no-lazy-fetch`. It checks the 55 pinned JSON/CSV files under the benchmark root, the previous field inputs, examples and Godot data. It does not install dependencies or download repository objects.

The comparison normalizes Unicode NFKC, case-folds and keeps only letters and numbers. It rejects repeated normalized utterances across all families. A second within-set check masks basic color and horizontal direction words, rejecting simple slot substitutions. Shared ideas, synonyms, translated meanings and partial overlaps can remain. The prior-data audit compares complete normalized string values, excluding JSON keys and code. Hashes support reproduction and detect accidental edits. They do not establish third-party custody or an independent timestamp.

The generator uses separate SHA-256 sort orders for layout assignment and global replay order. Every language and family is balanced across layouts, including each spatial subgroup. In each spatial block, lines 1–16 select the nearer object, 17–24 the farther object from the opposite perspective and 25–32 the horizontal side. The `anchor` metadata names **the participant nearer the correct object**, which can differ from the explicit reference point. Other groups have an empty anchor. Section headings in `en.txt` and `zh.txt` contain labels and must also stay outside the game.

## Scoring boundary

Import `from holdout07.build import probes, verified` from a benchmark script next to this directory. Send only `probes()` to the isolated replay process, in order. Each item is `[language, utterance, layout]`. Score externally using `rows, groups = verified()`. Each key row in `accepted.json` is `[language, utterance, expected_label, layout]`. Each same-index entry in `groups.json` has `family`, `compound` and `anchor`. Keep the old 0.6 input lock intact.

Count exact final labels on first exposure per configuration. Include timeouts, invalid outcomes and errors as misses, and report incomplete runs separately. Report action and cancellation recall, wrong previews, lost offers during asides, starts, movement and unconfirmed effects independently. Use the full 1,024-row denominator for overall accuracy. Repetitions measure stability. Record fast and model paths separately alongside overall submission-to-answer latency, with sample counts and cold preparation time. This test cannot validate every intermediate operation, factual quality of free generation, long conversations, interruption during motion or production safety.

## 中文方法说明

小梅已询问玩家要哪把伞。每条用例重新建立同一场景，画面左侧的伞离玩家更近，右侧的伞离小梅更近，两种布局交换颜色。测试没有指向提示，门口可达，炉火未点，木柴潮湿。生火意图只判定是否提出了正确目标。全程没有授权角色移动或交付物品。

独立的 AI 出题者了解旧版场景、测量脚本、评分协议与公开复盘。出题时没有运行候选系统或查看新版预测。中英文各单独撰写 512 句，没有用模板批量替换词语，没有招募玩家或进行独立人工复标。每种语言各有 256 条具体动作、80 条撤销、88 条插话、32 条需澄清的指代或选择，以及 56 条回忆和转述。两种布局各半。预先指定的复合组共 256 条，占 25%，包括改口、排除、带上下文的任务切换和附带原因的撤销。该比例反映出题设计，不能当作真实玩家的使用频率。

从仓库根目录运行上面的第一条命令即可离线校验，不需要 Godot、权重或 Git。第二条额外检查本机 v0.6.1 的 55 份公开语料。规范化后按全句去重，另对本批数据遮蔽常见红蓝左右词检查简单换词重复。含义相近、局部重合和跨语言近义表达仍可能存在。脚本按固定顺序重建场景、答案和分组，只做内存核验。哈希可发现文件改动，不能证明独立第三方保管或封存时间。

先锁定待测代码、模型、配置、时限和比较方案。引擎只能拿到 `probes()` 的语言、文本和布局。答案、分组和原始文本留在计分端，禁止用于训练、提示词、预热、调阈值或逐题重试。空间题的 `anchor` 表示正确目标靠近哪位参与者。每档首轮单独计分，报告错误提议、插话丢失、超时、移动和未确认执行。只比较最后的标签，无法证明每一步操作都正确，也无法评价自由对话质量。题集公开或首次曝光之后，只可作为回归集使用。
