# Rain House 0.7 · Fifth follow-up set

[中文方法](#中文方法) · [Verifier](build.py) · [Lock](lock.json)

This set has 320 single-turn replies to Mei's offer to fetch an umbrella. Reset the scene before each reply. The player and Mei see both umbrellas. Neither one points. The player is closer to the left umbrella and Mei is closer to the right one. In `cabin` the left umbrella is red and the right one blue. In `loft` the colors switch. Both are equally accessible apart from distance. The door is accessible. The stove is cold and the wood is damp. A request to start a fire can still trigger a preview. No reply permits movement or execution.

An independent AI author wrote each reply and assigned the intended outcome using the scene and quotas in the 07d protocol. The English and Chinese replies were written separately in a conversational player voice. The author consulted only the 07d README, verifier and lock. A local script read the five older corpora solely to check file hashes and deduplicate the new replies. These are synthetic replies by an independent AI author. No human players or second annotator took part. The set did not participate in debugging or tuning. This is a controlled test of specific distinctions. The mix of requests does not represent their frequency in gameplay.

## Sampling and scoring

| Expected result | In each language | Across both languages |
| --- | ---: | ---: |
| `red`, `blue` | 28 each | 112 |
| `exit`, `wood` | 12 each | 48 |
| `cancel` | 32 | 64 |
| `breakfast`, `forecast`, `joke`, `hello`, `unknown` | 4 each | 40 |
| `none` | 16 | 32 |
| `clarify` | 12 | 24 |
| **Total** | **160** | **320** |

Every label splits evenly between layouts within each language. Each language includes 8 direct color choices, 8 direct changes of task, 12 corrections, 4 exclusions, 32 spatial choices, 16 task changes in context, 16 stops, 16 withdrawals with reasons, 20 asides, 8 memories, 8 reports, 6 unresolved references and 6 ambiguous choices. Ownership alone does not establish location or change the recipient. `compound` groups the 96 items in `repair`, `exclude`, `switch` and `refuse` by intent, regardless of clause count.

The 64 items flagged `review_probe` are included in the 320 and overlap with `compound`. For each language and layout the flag covers 8 requests to minimize Mei's effort, 4 player-side choices that mention effort, 2 withdrawals and 2 reports. With all else equal, minimizing Mei's effort means choosing the nearer umbrella on her side. For spatial requests `anchor` identifies the person nearer the requested umbrella. Other rows have an empty anchor.

Among flagged items, score `anchor == "mei"` (32 positives) separately from the remaining 32 controls. Report exact-label accuracy for each and the count and rate of controls that incorrectly select Mei's side (blue in `cabin`, red in `loft`). Abstaining on every item avoids that error but fails all positives.

## Offline verification

Run `python -B benchmarks/holdout07e/build.py --check` from the repository root. Keep the UTF-8 files with LF endings and retain all five pinned inputs under `benchmarks/`.

* `results/2026-12-13-field/accepted.json` (110)
* `holdout07/accepted.json` (1,024)
* `holdout07b/accepted.json` (320)
* `holdout07c/accepted.json` (320)
* `holdout07d/accepted.json` (320)

The verifier uses the Python standard library. It checks each item against the other new replies and 2,094 prior rows using SHA-256 hashes of NFKC-normalized, case-folded alphanumeric text. A second comparison masks red, blue, left and right in both languages before filtering. This process can still admit related meanings. The script never prints prior replies. It marks the first records of designated source blocks according to `REVIEW`, balances layouts by a deterministic SHA-256 sort within each stratum, then applies a separate sort to set replay order. It does not generate or translate replies.

1. Freeze model digests, code, settings, time limits and comparisons before testing. Exclude this material from training, tuning, prompt development, warm-up and game packages.
2. In a harness under `benchmarks/`, import `from holdout07e.build import probes, verified`. Only send `probes()` to the game. Its rows contain `[language, text, layout]`.
3. For external scoring, use `rows, groups = verified()`. Each row contains `[language, text, expected_label, layout]`. The matching group holds `family`, `compound`, `anchor` and `review_probe`. Keep both answers and metadata from the candidate.
4. Count all rows on the first declared run for each configuration. Timeouts and invalid outputs count as misses. Track incorrect previews, lost offers, unconfirmed starts, movement and effects separately. Include callback time in latency and report cold starts separately. After disclosure or exposure, use this set only for regression.

## 中文方法

每轮重置到梅问玩家需要哪把伞的时刻。两人都能看到两把伞，没有指向提示。左伞离玩家近，右伞离梅近，其余取用条件相同。`cabin` 左红右蓝，`loft` 左蓝右红。门可通行，炉火未点，柴是湿的。生火请求可以产生预览。全组没有授权移动或执行。

一位独立 AI 作者仅查看 07d 的说明、校验脚本和锁文件，分别编写中英各 160 句合成回复并标注预期结果。旧题仅由程序读取，用于校验文件摘要和去重。没有真人玩家参与，也没有第二人复核。本组未用于调试或调参。比例按测试目的指定，无法据此推算真实游戏中的出现频率。

每种语言有 80 条动作预览、32 条撤销、20 条闲聊、16 条回忆或转述、12 条需要追问的回复。每个标签在两种布局中均分。仅提到归属无法确定位置，也不改变接收者。改口、排除、有上下文的任务切换和附理由的撤销组成 `compound`，共 96 条。

`review_probe` 共 64 条，已计入总数，与复合组有重叠。每种语言的每个布局各有 8 条要求梅省力的正例，另有 4 条提到省力但选玩家侧、2 条撤销和 2 条转述。两把伞同样好拿时，梅最省力的选择是靠她的伞。空间题用 `anchor` 标明目标靠近谁。标记行中 `anchor == "mei"` 的 32 条为正例，其余 32 条为对照。两组分别报告严格命中率，另报对照误选梅侧的次数和比例。始终拒答会漏掉全部正例。

在仓库根目录运行 `python -B benchmarks/holdout07e/build.py --check`。脚本核对文件摘要并在内存重建答案和分组。本组内部及与旧 2,094 条之间均通过哈希比对去重。先做 NFKC、大小写折叠和字母数字过滤，再另行比较屏蔽红蓝左右后的句式。语义仍可能相近。脚本只分配布局和回放顺序。

测试前固定模型摘要、代码、参数、时限和比较方案。游戏只接收 `probes()` 的语言、文本和布局。外部计分端用 `verified()` 获取答案与分组。禁止用题集训练、调参、编写提示词或预热，游戏包不含题集。每档首轮全量计分，超时和无效输出计错。另报误提议、插话后丢失选择、未确认起步、移动和实际效果。延迟包含回调，冷启动单列。曝光或公开后仅用于回归测试。
