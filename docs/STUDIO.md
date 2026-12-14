# GameCue Studio

[English](#inspect-a-decision) · [简体中文](#在编辑器里追踪一次判断) · Godot 4.8 · GameCue AI 0.7

## Inspect a decision

**Clause scope · beta** adds a third policy. Choose it in the room, press F8 and compare **Clause scope** in Studio. The two experimental switches are mutually exclusive. Clear both to return to Standard. See the [fourth study](SCOPE.md). For Unity use the [separate Unity Studio panel](../packages/com.lsm.gameai/README.md) and its own snapshot format.

**Compare policies.** In Rain House choose **Experimental phrasing** in the room menu. The switch invalidates the previous preview. F8 saves the current policy with the input. Open the JSON in Studio and change **Experimental phrasing**. Studio keeps the original column and replays the same input and scene on the other policy. Votes from the original policy are disabled for that comparison. Older files without a policy open in Standard. Replaying never calls the model. See the [paired evaluation](RESPONSIVE.md).

Enable **GameCue AI** under **Project Settings → Plugins**. Open **GameCue Studio** in the bottom panel. The panel has its own [planner](../godot/addons/gamecue_ai/refined.gd). You can use it without a running scene, model, key or network connection. It never calls a game's movement, inventory or confirmation handlers.

1. Press **Inspect** on the default line, “Red, wait, switch to blue”. Look for a proposal for `blue`. Scroll through the details to see the cancellation of the red choice and the new proposal. The game would still need to confirm the handoff.
2. Press **Replay**. With **Cache** enabled, the second run should show a cache hit. Click **Next**, **Previous** or a colored segment to inspect the corresponding stage. **Δ** marks changed results or a stage present on just one path. **—** means the path skipped that stage.
3. Click **Clear cache** and **Replay** again to compare a cold run. The left column retains the original trace. Replaying replaces only the comparison. **Inspect** starts a new comparison.
4. Enter “Pick the easiest to reach”. With **Experts** enabled and enough time, the planner requests `review`. Set **Budget µs** to `0` or turn **Experts** off and replay. The planner now asks for clarification. The budget controls admission to expert review. The local parser still runs.

The lab initially offers two umbrellas. Red is closer to Mei, blue is closer to the player. After **Open JSON**, **Use imported scene** lets you try another line against the recorded context. Clear it to use the umbrella scene for the next inspection. **Replay** always uses the recorded text and context with the current controls. Changing the text requires a fresh inspection before replay or export.

### Read a trace from your game

Use **Open JSON** with a single UTF-8 JSON object produced by `decide()` or `finish()`. For example, run this snippet once in a test scene. Use a fresh file name for each capture.

```gdscript
var planner := preload("res://addons/gamecue_ai/adaptive.gd").new()
var world := {
    "actor": "keeper", "revision": 8, "choosing": true,
    "targets": [
        {"id": "lamp", "aliases": ["lantern", "灯"], "actor_distance": 1.5, "player_distance": 4.0},
        {"id": "map", "aliases": ["map", "地图"], "actor_distance": 6.0, "player_distance": 2.0}
    ]
}
var trace := planner.decide("The one closer to you", world)
var path := "user://keeper-%d.local.json" % Time.get_ticks_usec()
if not FileAccess.file_exists(path):
    var file := FileAccess.open(path, FileAccess.WRITE)
    if file:
        file.store_string(JSON.stringify(trace, "", true, true))
        file.close()
        print(ProjectSettings.globalize_path(path))
```

Try “The one closer to me” in the imported scene. The candidate changes from `lamp` to `map`. The panel reads scene data only. Imported options never override the controls. The importer checks schema version 1, the context, stage timing, scores and data bounds. Limit files to 64 KiB, 10 levels of nesting and 64 entries per collection. Leave private dialogue and unnecessary game state out of a capture.

### Check expert disagreements

Open a completed `consensus` or `disagreement` trace that contains votes. First replay it with **Replay recorded votes** off to inspect local routing. Then enable it, pick a **Score floor** and replay again. If the new route reaches `review`, Studio applies that shared threshold to the recorded scores. A conflicting target or low score can veto the proposal. This is a local experiment, independent of the original model calibration. A recorded score is data, never authority to run an action.

Stage bars show measured work in trace order on a common scale. The first row is the reference, the second is the replay. A stage with zero measured time remains in the table. Recorded votes contribute zero model time to the replay because Studio does not load the model. Compare model performance using repeated measurements with the actual backend. A single replay measures the local decision path only.

### Keep a failure for review

**Save trace** writes the comparison if present, otherwise the reference. **New test case** asks for the expected decision and, for `propose`, `review` or `defer`, a target from the scene. It saves the observed trace separately from the human expectation in a `gamecue.regression` draft with `approved: false`. Open the draft to revisit that observation. Review the labels and redact private fields before using them elsewhere. Nothing is submitted or trained automatically.

Files stay in `user://gamecue_studio/`. The status line shows the full path. Recordings end in `.local.json`, drafts in `.draft.json`. In-memory traces disappear when the panel is unloaded.

## 在编辑器里追踪一次判断

**分句判断**是第三种可选策略。小屋里选「分句判断 · 测试」，按 F8，在面板里切换「分句判断」查看差异。两个实验开关互斥，都关闭就回到标准模式。[第四轮结果](SCOPE.md#中文) · [Unity 的独立面板和记录格式](../packages/com.lsm.gameai/README.md)

**对照前两种判断。** 在小屋菜单中勾选「实验性语句理解」，切换时旧预览会作废。F8 保存本句和当前模式。在 Studio 中打开 JSON，切换同名选项，原始列会保留，另一列用相同输入和场景重新判断。跨模式时不能复用旧投票，重放也不会启动模型。旧文件没有模式字段时按标准模式打开。[第三轮实测](RESPONSIVE.md#中文)

在 Godot 4.8「项目设置 → 插件」里启用 **GameCue AI**，打开底部的 **GameCue Studio**，需要时点击 **中文**。面板独立运行，无需启动游戏、加载模型或联网。它只展示判断过程，不会调用游戏里的移动、背包或确认逻辑。

1. 保留默认句子「红的好了，啊等等，换成蓝的」，点「分析」。右侧应显示提议选择 `blue`，仍需确认。向下滚动，可以看到撤销红伞和提议蓝伞的操作顺序。
2. 保持「缓存」开启，点「重放」。第二次应命中缓存。点「上一步」「下一步」或耗时条上的色块，可以查看对应阶段。**Δ** 表示两次结果有变化或只有一次经过该阶段，**—** 表示跳过。
3. 点「清空缓存」再重放，对比冷启动。每次重放都保留最初记录，只替换对照结果。再次「分析」才会建立新的基准。
4. 输入「拿最顺手的」。开启「专家」且时限充足时会请求复核（`review`）。把时限改成 `0` 微秒，或关闭「专家」，重放后应改为询问玩家（`clarify`）。时限控制能否进入复核，基础语义解析仍会执行。

默认场景中红伞离小梅近，蓝伞离玩家近。用「打开记录」导入游戏里的 JSON 后，勾选「沿用导入场景」，可以直接换一句话测试原场景。取消勾选后，再点「分析」会回到双伞场景。「重放」始终保留原句和原场景，按面板中的当前配置重新计算。编辑文字后需要重新分析才能重放或导出。

### 使用自己的场景

把上方 [GDScript 示例](#read-a-trace-from-your-game) 放进测试场景的函数里运行一次，打开输出路径中的文件。守门人手边有灯，玩家身边有地图。将输入改成「离我近的那一件」，点「分析」，目标会从 `lamp` 变为 `map`。

每个文件存一条 `decide()` 或 `finish()` 返回的 v1 记录。请使用 UTF-8 JSON，大小不超过 64 KiB，嵌套深度不超过 10，每层集合最多 64 项。面板校验上下文、阶段耗时、分数等字段。导入的配置不会覆盖面板上的设置。录制前去掉不必要的世界状态和私人对话。

### 查看专家分歧

导入含投票的 `consensus` 或 `disagreement` 完整记录。先保持「回放已记录投票」关闭，查看本地决策走到了哪一步。再勾选该选项、改动「最低分」并重放。如果这次仍进入 `review`，面板会让所有历史投票按同一分数门槛重新表决。目标不一致或分数过低都可能撤回提议。这项实验不会修改原模型的校准数据，也不会授权游戏执行动作。

耗时条按记录中的阶段顺序排列，共用一个刻度。上方是原始记录，下方是本地重放。耗时为零的阶段仍保留在表格里。面板不会重新加载模型，复用历史投票时模型耗时记为零。单次重放只能说明这一轮本地决策用了多久。评测模型速度时，请用真实后端反复测量。

### 记录错误用例

「保存记录」优先保存最新重放结果，没有重放时保存原始记录。「新建用例」要求手动选择期望行为。对 `propose`、`review`、`defer` 还要指定场景内目标。草稿将预期标签和实测结果分开保存，类型为 `gamecue.regression`，默认 `approved: false`。再次打开草稿即可检查原始判断。训练前仍需人工审核标签、清除隐私字段。面板不会自动上传或训练。

文件存放在 `user://gamecue_studio/`，状态栏显示完整路径。记录以 `.local.json` 结尾，草稿以 `.draft.json` 结尾。关闭插件后，未保存的内存记录会丢失。

### Verification / 验证

From the repository root, set `$engine` to the Godot 4.8 console executable. 在仓库根目录运行，`$engine` 指向 Godot 4.8 控制台程序。

```powershell
& $engine --headless --path godot --script res://tests/studio.gd
```

[Panel / 面板源码](../godot/addons/gamecue_ai/studio.gd) · [Tests / 自动化测试](../godot/tests/studio.gd)
