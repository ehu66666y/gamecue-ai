# Rain House · Which local model helps with an action?

[中文](#中文) · [Protocol](../benchmarks/SCOPE07.md) · [Inputs and labels](../benchmarks/holdout07d/README.md) · [Raw runs](../benchmarks/results/2026-12-14-scope/) · [Paired changes](../benchmarks/results/2026-12-14-scope/paired.csv)

**For this room, try the BGE-only kit first.** With the new clause policy, adding Qwen left the total at 220/320, raised wrong previews from 12 to 17 and increased the 95th percentile wait for reviewed turns from 17.533 to 56.330 ms. Even the best total misses 100 replies. Keep explicit confirmation. The Godot room still starts in Standard.

![Fourth study. Read each row as the same 320 prompts.](scope.svg)

## Try it

In the 0.7 Godot demo, enable **Clause scope · beta** in the Rain House menu. Ask Mei to fetch an umbrella, then change your mind halfway through a sentence. Compare “the one closer to you” with “the one closer to me”. The room supplies distances. A correction can replace a choice. A withdrawal can invalidate it. Naming a door does not authorize a different verb such as walking to it. Change policy to revoke the current preview. Press **F8** to save a local trace for [Studio](STUDIO.md). Windows users can also start the executable with `-- --scoped-turns` or `-- --experimental-turns` for the previous policy. Use one switch at a time.

## How the comparison works

An independent AI author wrote and labeled 160 English and 160 Chinese replies without seeing the implementation or prior items. The [verifier](../benchmarks/holdout07d/build.py) screened them against 1,774 previous records, also masking color and direction words. Related meanings can survive. The code and test inputs were frozen at `6c90ca9` before scoring. Earlier development runs used the third set. The fourth set is now public regression material. No human player sample or second labeler was involved.

A fresh offer and one of two mirrored layouts precede each reply. Each of three policies ran with no models, BGE Small Chinese Q8 alone, and BGE plus Qwen2.5-0.5B-Instruct Q4_K_M. All nine runs used the same 320 inputs. **2,880 observations represent 320 distinct replies.** Each match requires the intended target or response category. A wrong preview proposes a different target or proposes an action when none was expected. All runs withheld confirmation. This tests the preview boundary only.

| Tier | Correct standard → responsive → scoped | Corrected / regressed vs standard | Scoped action / 160 | Wrong target + unsolicited | Inline P95 | Reviewed P50 / P95 |
| --- | --- | --- | --- | --- | --- | --- |
| Offline | 199 → 201 → 216 | 26 / 9 | 89 | 7 + 4 | 0.654 ms | No worker |
| BGE | 200 → 204 → 220 | 29 / 9 | 93 | 8 + 4 | 0.677 ms | 9.472 / 17.533 ms |
| BGE + Qwen | 201 → 206 → 220 | 28 / 9 | 93 | 12 + 5 | 0.694 ms | 42.552 / 56.330 ms |

- With both models, actor-effort requests improved from 7 to 21 of 32. Matched controls stayed at 19/32. The probes overlap the main groups. See the CSV for gains, losses and exploratory exact paired tests without multiplicity correction.
- All three scoped runs recognized 54/64 withdrawals. Ten were missed. Nine left a choice unresolved. None created a preview on that turn. No unconfirmed effect or timeout occurred in the nine runs.
- Only 14/320 scoped requests in each model tier went to a worker. A whole-run P95 can hide every one of them. Report worker waits separately. The small tail sample is sensitive to scheduling. These are headless waits on Windows x64, Ryzen 9 9950X3D2, Godot 4.8 capped at 60 FPS, four CPU threads. Startup, prefill and setup are separate. No estimate of rendering, Unity, phones or other hardware follows.
- The target was 90% for overall and action accuracy, 98% for withdrawals and zero wrong previews. All configurations missed these quality targets. Inline P95 met 1 ms. Only BGE met 20 ms on the reviewed path.

## 中文

**做这间小屋的原型，建议先用 BGE 轻量包。** 开启分句判断后，单用 BGE 和再加 Qwen 都答对了 220/320 句。加上 Qwen 后，错误预览从 12 次升到 17 次，后台复核的 P95 等待从 17.533 毫秒升到 56.330 毫秒。两种配置都还有 100 句没答对。小屋继续默认使用标准模式，动作需要玩家确认。

### 自己试一次

在 0.7 小屋菜单里选「分句判断 · 测试」。让小梅拿一把伞，先说「离你近的那把」，再改成「不对，离我近的」。游戏提供双方到物体的距离，分句判断负责区分指代、改口和撤销。如果门只有「走到门口」这项能力，玩家要求「开门」时不能擅自改成走过去。切换模式会撤销旧预览。按 **F8** 把原话和现场信息保存到本机，再在 [Studio](STUDIO.md) 比较。Windows 也可以在程序后加 `-- --scoped-turns`。上一轮用 `-- --experimental-turns`，一次只传一个开关。

### 数据怎么读

独立 AI 出题并标注，中英文各 160 句。出题时没有查看游戏实现和旧题原文。脚本对照 1,774 条旧记录去重，并额外屏蔽红蓝和左右再比一次。语义仍可能相近。研发阶段用第三轮题调试，在提交 `6c90ca9` 固定代码和第四轮题集后才评分。现在这批题只能当回归集。样本来自合成输入，没有真人玩家参与或第二人复标。

每句从新一轮拿伞提议开始，两个布局交换伞的颜色。每种策略在三档配置下各跑一遍，合计 2,880 条观察记录，对应 **320 句不同的话**。其中 160 句要求动作，64 句撤销，40 句闲聊，32 句叙述，24 句需要澄清。答对要求目标或回复类别符合预先标注。所有测试都不给确认，专门观察误提议和越权执行。

| 配置 | 标准 → 上轮 → 分句答对数 | 相对标准改对 / 改错 | 分句动作命中 / 160 | 选错目标 + 无需行动却提议 | 直接回复 P95 | 后台等待 P50 / P95 |
| --- | --- | --- | --- | --- | --- | --- |
| 纯规则 | 199 → 201 → 216 | 26 / 9 | 89 | 7 + 4 | 0.654 毫秒 | 无后台调用 |
| BGE | 200 → 204 → 220 | 29 / 9 | 93 | 8 + 4 | 0.677 毫秒 | 9.472 / 17.533 毫秒 |
| BGE 加 Qwen | 201 → 206 → 220 | 28 / 9 | 93 | 12 + 5 | 0.694 毫秒 | 42.552 / 56.330 毫秒 |

- 双模型下，要求角色挑选省力目标的 32 句，标准版答对 7 句，分句版答对 21 句。另 32 句对照题两版都答对 19 句。专项题已计入总数。配对表也列出逐句得失和未经多重校正的探索性检验。
- 三档分句判断都识别了 54/64 次撤销，漏掉 10 次，其中 9 次保留了待选状态。当次均未产生动作预览。九次运行都没有超时或未经确认就执行的情况。
- 每个模型档只有 14/320 句走后台。看整体 P95 会漏掉这些慢请求。后台样本少，尾部耗时容易波动。测量环境为 Windows x64、Ryzen 9 9950X3D2、Godot 4.8 无界面、60 FPS 上限和 4 个 CPU 线程。加载、预热和布置世界另计。这组数字不能外推到渲染帧率、Unity 或手机。
- 总命中和动作命中目标均为 90%，撤销为 98%，错误预览目标为零。三档都未达到这些质量目标。直接返回 P95 均低于 1 毫秒，后台复核只有单 BGE 达到 20 毫秒目标。

## Verify / 离线复算

```sh
python -B benchmarks/replay07e.py --check
python -B benchmarks/replay07e.py --check --require-targets
```

The first command checks the records. The second deliberately returns a failing status for missed targets. 第一条复算原始记录，第二条同时检查目标，本轮数据会返回未达标。
