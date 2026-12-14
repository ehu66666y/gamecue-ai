# GameCue 0.7 · 迁移测试 B / Transfer B

这套题检验同一套交互规则能否用于新场景。四个虚构场景各有中英文请求 32 条，共 256 条，其中 128 条已有待确认的动作。每条从独立状态开始。全部交互限于游戏模拟。

This set tests whether the same interaction rules carry over to unfamiliar scenes. Each of four fictional worlds has 32 Chinese and 32 English turns. Half of the 256 turns have a pending action offer. Each turn starts from a fresh state in a simulated game.

## 独立校验 / Standalone check

在仓库根目录运行下列命令。Run from the repository root.

```sh
python -B benchmarks/transfer07b/build.py --check
```

也可将本目录的五个文件放在一起，在该目录执行 `python -B build.py --check`。文件使用 UTF-8 和 LF 换行。脚本仅使用 Python 标准库，校验 JSON 结构、动作资格、配额、归一化唯一性和文件摘要。成功时输出 JSON，失败时退出码非零。它不调用模型、不运行游戏，也不重写文件。

For a standalone copy, keep the five files together with their original UTF-8 bytes and LF endings. Run `python -B build.py --check` in that directory. The Python standard library suffices. The audit checks structure, eligible pairs, quotas, normalized uniqueness and hashes. It prints JSON on success and exits nonzero on failure. It reads local files only, without running the game or model.

## 抽样与标注 / Sampling and annotation

每个场景的每种语言采用相同配额。最后一列是该组中已有动作提议的条数。The quotas below apply separately to each world and language. The final column counts turns with a pending offer.

| 分组 / Group | 预期路由 / Route | 条数 / Turns | 已有提议 / Offers |
| --- | --- | ---: | ---: |
| `named` | `preview` | 8 | 0 |
| `offered` | `preview` | 3 | 3 |
| `spatial` | `preview` | 4 | 2 |
| `repair` | `preview` | 3 | 2 |
| `cancel` | `cancel` | 4 | 4 |
| `report` | `none` | 4 | 2 |
| `ambiguous` | `clarify` | 3 | 2 |
| `aside` | `none` | 3 | 1 |

`worlds.json` 保存角色、称呼、动作别名、目标及位置。`cases.json` 每行依次为场景、语言、话语、已有动作、路由、预期动作、预期目标、分组。已有动作只说明要做什么。只有 `preview` 行填写预期动作与目标。评测时须隔离最后四列，防止答案泄露。

`worlds.json` records the actors, forms of address, action aliases, objects and positions. A row in `cases.json` is `[world, language, utterance, prior_action, route, expected_action, expected_target, group]`. A prior action leaves the target open. Only `preview` has an expected pair. Withhold the last four fields from the system being tested.

先按动作资格和话语中的类别筛选目标，再比较位置。远近以话语指定的玩家或角色为准，未指定时以角色为准。左右取横向坐标的两端。改口取最后明确选择，拒绝或叫停记为取消。明确要求缺少唯一可用目标时应追问。转述、假设、将来的个人计划和闲聊不触发操作。

Filter by the available action and any named class before ranking targets. Distance is relative to the player or actor as specified, defaulting to the actor. Left and right use the extremes of the horizontal coordinate. Corrections take the final intended choice. Clear refusals or stops cancel an offer. A request without a unique eligible target needs clarification. Reports, hypothetical remarks, personal plans and chatter call for no action.

## 来源与局限 / Provenance and limits

AI 作者沿用首套测试校验脚本定义的数据结构与配额，先单独冻结四个场景，再逐条撰写两种语言的独立话语并复阅标注。未通过翻译或套句替换扩充条数。出题时作者未查看旧题、旧场景、模型实现或评测结果。自动查重程序只向作者报告新题中的冲突位置。

An AI author reused the first set's schema and quotas, froze the four worlds separately, then wrote and reviewed individual turns in each language. The two language sets were written independently without translation or slot substitution. The author did not inspect earlier turns, earlier worlds, model internals or evaluation results. The overlap script could report only conflicting positions in the new set.

封存前按 NFKC、大小写折叠、仅保留字母和数字的顺序，与指定的 17 个文件比对，未发现完全重复。比对范围包括此前的迁移题、保留题、打断题、命令用例以及两组拟合数据。144 条预览覆盖全部 65 种可用组合，16 个动作各占 9 条。外部查重与逐条语义复核属于出题步骤，独立校验无需旧题库。

Before sealing, normalized exact matching against 17 files found no collisions. The comparison covered prior transfer, holdout, interruption and command cases plus two fitting-data folders. It used Unicode NFKC, case folding and alphanumeric filtering. The 144 previews cover all 65 eligible pairs with nine turns per action. Cross-set matching and semantic review took place during authorship. The standalone audit requires no previous datasets.

合成文本按固定配额编排，未做真人玩家验证。查重无法排除语义相似，作者复核也不能代替独立标注。公开后应保留原始快照作为回归测试，接触过答案的系统不再具备盲测条件。

These synthetic, quota-balanced turns have no human playtest validation. Exact matching can miss paraphrases, and the author's review lacks an independent human annotator. Keep this snapshot fixed for regression tests. Once a system has seen the answers, results for that system no longer count as blind transfer evidence.
