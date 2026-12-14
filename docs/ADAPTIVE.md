# GameCue AI 0.7 · Adaptive decisions / 自适应判断

[中文](#中文) · [Studio](STUDIO.md) · [Model selection](ADAPTIVE-FIT.md) · [Data](../benchmarks/results/2026-12-14-adaptive/) · [Protocol](../benchmarks/holdout07/README.md)

This page records the first 0.7 evaluation. For the current Rain House adapter see the [second study](REFINEMENT.md). 本页为 0.7 首轮记录，当前小屋采用[第二轮改进版](REFINEMENT.md#中文)。

## Use a live scene

The Godot 4.8 planner proposes an interaction. A game supplies the visible objects, checks permissions and handles confirmation. The planner cannot move a character. It can run without a model. This development build adds the planner to Rain House. The Unity package retains its existing API.

Open `godot/project.godot`, press **F5**, select **English** and ask for an umbrella. Say “Red, wait, switch to blue”. Inspect the preview, ask “What’s for breakfast tomorrow?”, then stop. Try “Closest to you” again after switching layouts. **F8** writes an opt-in local trace with the input and scene snapshot. Use **Project → Open User Data Folder** to find `gamecue-*.local.json`. In [GameCue Studio](STUDIO.md) open the file, inspect the stages and compare a replay. Replaying recorded votes cannot measure inference latency. Check for private text before sharing any trace.

A game can supply entirely different nouns and target IDs. Keep one planner per speaker. This example belongs in a Godot script with the add-on installed.

```gdscript
const Decision = preload("res://addons/gamecue_ai/adaptive.gd")
var planner = Decision.new()

func example():
    var context = {
        "actor": "host", "revision": 7, "choosing": true,
        "targets": [
            {"id":"lamp", "aliases":["lamp","灯"], "actor_distance":2.0, "player_distance":5.0},
            {"id":"map", "aliases":["map","地图"], "actor_distance":5.0, "player_distance":2.0}
        ]
    }
    planner.prepare(context)
    var turn = planner.decide("lamp, actually map", context, {"budget_us":16000})
    assert(turn.decision == "propose" and turn.target == "map")
    assert(turn.requires_confirmation)
```

- Filter visibility first. Bump the revision when ownership, location, permissions or available actions change. The planner accepts up to 32 entries each in `targets`, `actions` and `conditions`. IDs must be unique across the three lists. Give every entry lowercase `aliases`, and actions a list of `verbs`. A relative choice needs a distance for every candidate. Missing distances or ties lead to clarification.
- The English and Chinese rule set handles a bounded set of clauses, exclusions, negation and reported speech. Read `decision`, `target`, `reason` and `operations` together. Operations describe a proposed interpretation. A `defer` records a possible condition. The host must reevaluate it before proposing any later action. A display label or a companion's response cannot authorize an effect.
- `prepare` builds distance indices. The optional 16-entry cache keeps only parses for one serialized scene. A context change drops them. `cache: false` disables this cache. It is distinct from embedding anchors and the decoder prefix cache. No previous execution permission is cached.
- An indirect reach request can produce `review`. Schedule evidence off the main thread. Pass back `finish(ticket, live_context, votes, calibration)` for the **current** scene. For example, use `[{"expert":"ranker","score":0.91,"target":"lamp","us":800}]` with `{"ranker":0.85}`. One to five different configured experts may endorse the same candidate. A late, incomplete, duplicate, weak, stale or disagreeing result cannot produce a proposal. An obsolete ticket returns an empty dictionary. Discard it.
- The game sets the review budget. The planner defaults to 16,000 µs. Rain House allows 200,000 µs for asynchronous review. The budget limits admission and acceptance of evidence. It cannot preempt a native call or impose a hard frame deadline. Use `experts: false` for immediate clarification. Call `poll()` each frame and `close()` at shutdown when using the demo adapter. Preserve a separate stop input.
- The [sample worker](../godot/addons/gamecue_ai/adaptive_review.gd) compares two cached semantic anchors. If the encoder abstains in the Review tier, Qwen scores a binary relation against a reusable prefix. The sample applies conditional escalation. It does not run five parallel models or rely on open-ended generation. A score is evidence for one relation, not an estimated success probability. Other requests can use the existing [side dialogue](SESSION.md) and game-authored facts.

## Evidence

![Paired Rain House measurements](adaptive-results.svg)

The runtime, harness and question set were frozen at `ca332b1` before scoring. One AI author created 512 Chinese and 512 English follow-ups separately from the planner. The author knew the scenario. No players were recruited and no independent human relabeling was performed. The [input lock](../benchmarks/holdout07/lock.json) checks exact normalized overlap with an earlier corpus. Similar meanings and wording are still possible. Treat this public set as regression data from now on.

Both adapters saw the same 1,024 cases, in the same order, with a fresh pending umbrella choice each time. Only language, text and layout entered Godot. A separate Python process scored the final observable label. Each configuration ran once per unique case. The 6,144 rows cover six runs of the same inputs. The 256 compound cases overlap the other categories. A matching answer tests a game-defined label, not the quality of free conversation.

| Configuration | Exact / 1,024 | Actions / 512 | Cancel / 160 | Compound / 256 | Wrong previews | P95 wall |
|---|---:|---:|---:|---:|---:|---:|
| 0.6 offline | 523 | 250 | 86 | 62 | 57 | 0.447 ms |
| 0.7 offline | 733 | 344 | 117 | 170 | 19 | 0.480 ms |
| 0.6 BGE | 524 | 250 | 86 | 62 | 57 | 0.457 ms |
| 0.7 BGE | 735 | 345 | 117 | 170 | 19 | 0.497 ms |
| 0.6 BGE + Qwen | 524 | 250 | 86 | 62 | 57 | 0.450 ms |
| 0.7 BGE + Qwen | 735 | 345 | 117 | 170 | 19 | 0.506 ms |

With BGE and Qwen available, the new adapter gained 232 answers, lost 21, kept 503 correct and still missed 268. It matched 405/512 Chinese and 330/512 English inputs. Of 364 previews, 7 chose the wrong target on an action and 12 proposed an action on a recollection. The old adapter chose the wrong target twice. All 176 asides preserved the outstanding choice, but only 140 received the expected label. There were zero unconfirmed executions during the observation window (decision plus three simulated steps). This is a bounded test, not a safety guarantee.

The measured overall 71.8%, action 67.4% and cancellation 73.1% miss the respective 90%, 90% and 98% goals. **Use previews and a direct stop control.** The public 110 cases used during development are excluded. Relative gains come mostly from the adapter. Only one new case used the asynchronous action review in each model tier. The worker flag does not count all semantic lookups.

### Latency

Godot 4.8, Windows x64, headless, 60 FPS cap, four CPU inference threads. Wall time starts before the follow-up and includes waiting for its result. Scene setup, model loading and prefill are recorded separately. Percentiles use the nearest rank. A separate [warm probe](../benchmarks/results/2026-12-14-adaptive/review.json) alternated two known prompts and two layouts with 4 warmups and 32 timed requests per path.

| Path | Call returned P50 | Answer P50 | Answer P95 | Decoder stage P50 |
|---|---:|---:|---:|---:|
| 0.7 BGE | 0.246 ms | 15.968 ms | 16.063 ms | skipped |
| 0.7 BGE + Qwen | 0.292 ms | 32.541 ms | 32.616 ms | 23.368 ms |
| 0.6 Review | 0.370 ms | 32.639 ms | 32.717 ms | uninstrumented |

The decoder missed the 20 ms target. Both decoder paths typically waited two frames. The small difference cannot establish a general speedup. This test measures warm service on one desktop. It does not measure mobile devices, rendering performance, player behavior or cold starts.

### Reproduce

Run these read-only checks in the source tree or extracted benchmark archive with Python 3.11+. No weights, network, Git history or Godot installation are needed. The optional `--prior` overlap audit on `build.py` additionally needs the historical Git objects.

```sh
python benchmarks/holdout07/build.py --check
python benchmarks/replay07e.py --check
```

Saved runs use the distance sorter from [the original revision](https://github.com/ehu66666y/gamecue-ai/tree/32dcb8f). Use that checkout for the historical capture commands below. The current release sorts mixed integer and fractional distances numerically.

To repeat a capture on Windows, supply the exact engine and approved Review project matching [metadata](../benchmarks/results/2026-12-14-adaptive/metadata.json). Both commands require a new destination. The first checks the playable scene and eight public examples. The second replays the now-public cases. The archived checks verify internal consistency and file hashes. They do not constitute independent replication.

```powershell
python benchmarks/adaptive.py --smoke --engine $engine --kit $reviewProject --out .artifacts/07-smoke
python benchmarks/adaptive.py --capture --engine $engine --kit $reviewProject --out .artifacts/07-repeat
```

## 中文

### 在小屋里试一次改口

用 Godot 4.8 打开 `godot/project.godot`，按 **F5**。先让小梅拿一把伞，再说“红的好了，等等，换成蓝的”。看清预览后先别确认，问她明天早上吃什么，再取消。交换布局，重复说“递给我离它近的那一把”，看她会不会跟着物品位置改选。

按 **F8** 才会把当前句子和场景写入本机。通过 Godot 的“项目 → 打开用户数据文件夹”找到 `gamecue-*.local.json`，在编辑器底部的 [GameCue Studio](STUDIO.md) 打开它。可以逐步看耗时、改预算、复算旧票，或导出待审用例。复算旧票不重新执行推理。文件里有输入原文，分享前先检查。当前新增判断流程接在 Godot，Unity 仍用已有接口。

### 换成自己的物品

上方 GDScript 示例把两把伞换成灯和地图。每个说话角色持有自己的判断器。先过滤角色看不到的东西，再提供对象、距离、动作和前置条件。三个列表各限 32 项，ID 跨表唯一。物品易主、位置或权限变化时，更新场景版本。缺距离、距离相同、专家意见冲突或证据过期时，让玩家再指一下。

- `prepare` 预计算可见物体的距离顺序。最多复用当前场景的 16 条语言解析。模型的向量锚点和解码器前缀另行管理。任何缓存都不保存执行许可。
- `decide` 返回提议、取消、追问、闲聊、忽略、延后或请求复核。比如“别去拿伞，帮我关门，等雨停了再出去”可以拆成撤销、关门预览和等待条件。开发者要先配置对应动词和条件。条件满足时必须重新检查，不能照抄旧提议执行。
- 收到 `review` 后，后台收集证据，再用最新场景调用 `finish`。接口接收 1 至 5 个不同专家的意见。示例先比较语义向量，证据不足时再让 Qwen 判断是否指向同伴身边最近的物体。多个模型并未全部常驻并行。模型只判断预选目标，确认权留在游戏。
- 判断器默认给复核 16 毫秒，小屋给异步复核 200 毫秒。这个预算控制采纳结果的时限，不能强制终止底层原生推理。禁用专家后直接追问。示例由每帧轮询接收结果，退出时释放工作线程。训练和设备选型见[实测说明](ADAPTIVE-FIT.md)。

### 怎么看这批结果

先把代码和评测器固定在 `ca332b1`，再用同一批中英文各 512 句的模拟口语测试新旧版本。每轮都从小梅在等玩家选伞开始。引擎只拿到语言、句子和房间布局。标准答案留在外部，据最终可观察到的结果计分。模型、运行库和输入摘要都在[记录](../benchmarks/results/2026-12-14-adaptive/)里。上面的四条 `--check` 命令可离线复算。

这些句子由另一名 AI 编写，没有招募真人玩家或做独立人工复标。对照旧库检查了规范化文本重复，不能排除语义相似。三档、新旧各一轮一共 6,144 条记录，独立输入仍是 1,024 条。首次曝光后只作为回归集。另有 110 条旧题参与开发，不算在新题里。

在 BGE 与 Qwen 都可用的情况下，中文命中 405/512，英文命中 330/512。新版比旧版改对 232 句，改错 21 句。复合句从 62/256 提高到 170/256。176 次闲聊都保留了原来的选伞状态，其中 140 次答对。364 个预览中有 19 次错误，12 次把回忆当成指令，7 次选错了目标。旧版选错目标只有 2 次。判断结束后再推进三步，未发现绕过确认的行动。

整体命中 71.8%、动作 67.4%、撤销 73.1%，均未达到预期的 90%、90%、98%。**保留预览和直接停止按钮。** 三档相差最多两句，主要收益来自场景判断。每个带模型档只有一条新口令走了动作复核线程，其他语义检索不计在该线程里。

上表的全程 P95 包含等帧，加载和预热单列。另用两句公开的间接表达和两套布局，预热 4 次后每条路径各计 32 次。四线程 CPU、Godot 无界面、上限 60 FPS 的条件下，向量复核中位等待为 15.968 毫秒，继续调用生成模型约 32.541 毫秒。解码阶段本身为 23.368 毫秒，未达到 20 毫秒。与旧版复核的差距太小，不能据此认定普遍加速。未测手机真机和实际渲染帧率。
