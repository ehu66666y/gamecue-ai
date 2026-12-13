# Gameplay APIs / 游戏接口

All examples use [these JSON files](../godot/data/edge). IDs use `A–Z a–z 0–9 . _ -`, up to 64 characters unless noted. Treat them as opaque keys. The game validates state, loads assets and applies actions. See the [OpenAPI contract](openapi.json) and [command checks](COMMAND-CHECKS.md).

所有示例共用[这批 JSON](../godot/data/edge)。默认 ID 最长 64 个字符，使用英文字母、数字、点、下划线和短横线。ID 只用来查游戏自己的表。模型没有文件或场景访问权。

| Event / 事件 | C# | Godot | Loopback / 本机 | CLI |
| --- | --- | --- | --- | --- |
| Character / 角色 | `GameAIClient.DecideAsync` | `decide_control` | `POST /v1/control` | `control` |
| Lookup / 查找 | `GameAIClient.SearchAsync` | `search` | `POST /v1/search` | `search` |
| Image or video / 图像或视频 | `MediaClient.GenerateAsync` | `generate_media` | `POST /v1/media` | `media` |
| Test command cases / 测口令 | `ControlChecks.RunAsync` | `check_control` | No public test endpoint / 不暴露测试端点 | `check-control` |

<a id="control"></a>
## Character control / 角色控制

Start with [control.en.json](../godot/data/edge/control.en.json) or [control.json](../godot/data/edge/control.json). Submit one decision when a command or world event occurs. Never call inference from a physics loop. A host supplies 2–8 options with unique IDs of at most 16 characters and labels of at most 80 UTF-16 units. Local providers receive only IDs and labels for the options, plus applicable language, input and context. The bridge receives the full table.

玩家发出指令或世界事件触发时提交一次。每帧只运行游戏自己的运动逻辑。游戏提供 2–8 条可用动作，每个候选 ID 最长 16 个字符，标签最长 80 个 UTF-16 单元。桥接收完整请求，构建模型输入时只取选项 ID 和标签，以及必要的语言、输入和上下文。

| `action` | `targetId` | `pace` | Host / 游戏负责 |
| --- | --- | --- | --- |
| `walk`, `run`, `follow` | Required / 必填 | `0 < pace ≤ 1` | Resolve marker, speed, route, stamina, collision and follow distance / 路标、速度、路线、体力、碰撞和跟随距离 |
| `face`, `interact` | Required / 必填 | 0 | Confirm target, range and locks before acting / 复核目标、距离、交互权限 |
| `idle`, `stop` | Omit or null / 省略或空值 | 0 | Remain stationary / 保持静止 |

`fallback` must name a stop or idle option. `revision` is a nonnegative integer. Increment it before issuing a new request, on manual input, despawn or scene transition. Reject a late reply even if the same target still exists. Resolve the ID again at application time. Never execute a command twice. `haltOn` accepts up to 32 plain phrases of up to 48 UTF-16 units. A case-insensitive substring match immediately returns the stationary fallback with `reason=halted`. A stop phrase does not cancel an older request by itself. Invalidate the old revision first.

保底必须指向停步或待机。给角色分配非负整数版本号，在新请求、手动接管、角色消失或切换场景时递增。执行前重新查目标，拒绝旧版本和重复交互。可选 `haltOn` 最多 32 个短语，每个最多 48 个 UTF-16 单元。命中子串直接返回 `halted`。已有请求仍需取消或作废。保留手动停止入口。

```csharp
// In a Unity component on the main thread, using the sample GuideMotor.
motor.Begin(request);
var reply = await client.DecideAsync(request, DeploymentTier.Intent, sceneToken);
if (motor && !sceneToken.IsCancellationRequested)
    motor.TryApply(reply, reachableMarkers);
```

```gdscript
# Inside the demo. Only the game knows where these markers are.
request.revision = _guide.halt()
var decision := await GameCueAI.decide_control(request, "intent")
if is_instance_valid(_guide) and not decision.is_empty():
    _guide.apply_decision(decision, _targets)
```

The [sample pier](https://github.com/ehu66666y/gamecue-ai/blob/main/godot/demo/guide.gd) has a clear straight path and uses [CharacterBody2D](https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html). Use [NavigationAgent](https://docs.godotengine.org/en/stable/tutorials/navigation/navigation_using_navigationagents.html) for real maps. The [Unity motor](https://github.com/ehu66666y/gamecue-ai/blob/main/packages/com.lsm.gameai/Samples~/Harbor/GuideMotor.cs) requires a baked NavMesh and an active agent. Account for [pending paths](https://docs.unity3d.com/2022.3/Documentation/ScriptReference/AI.NavMeshAgent.SetDestination.html). Both samples reserve non-movement interactions for the host.

渡口栈桥是无遮挡直线。正式地图需使用导航、碰撞、可达性检查和卡住恢复。Unity 示例需先烘焙 NavMesh。两个示例的交互权限都交给宿主。对玩家口令建议使用 `intent`，只对状态驱动的自主选择考虑生成。生成档失败且有输入时，可在剩余时间内尝试向量匹配。没有模型或匹配不明确则静止。

<a id="search"></a>
## Search / 搜索

[Bag example](../godot/data/edge/search.en.json) · [中文行囊](../godot/data/edge/search.json)

Pass 1–32 currently visible `entries` of `{id,label}` with labels of up to 128 units, one `input` of up to 256 and `limit` 1–8 (default 3). Filter a large world by region, quest state, ownership and language first. Shortlist by page or using your existing index. Scores are cosine similarities. Above-threshold results preserve input order on ties. A search can return multiple IDs, including none. It cannot use an item or unlock a quest.

先按区域、进度、归属和语言预筛，输入 1–32 个可见条目。标签最长 128 单元，查询最长 256，返回 1–8 项以内，默认最多 3 项。按余弦相似度降序，同分保留原顺序。可返回空列表，不自动使用物品或解锁任务。

```csharp
var result = await client.SearchAsync(query, DeploymentTier.Intent, sceneToken);
foreach (var key in result.Matches)
    if (visibleItems.TryGetValue(key, out var item)) ShowItem(item);
```

```gdscript
var result := await GameCueAI.search(query)
for key in result.get("matches", []):
    if visible_items.has(key):
        show_item(visible_items[key])
```

When no model is ready, no score clears the threshold, the input exceeds the profile budget or the provider fails, `source=literal` performs a case-insensitive substring search. No synonyms are generated. C# reuses the last ordered label set and its vectors. A cold C# search sends at most eight labels plus the query per batch under a shared deadline. The Godot callback receives the query and up to 32 labels together. Budget input plus all labels against the profile. Recreate caches when changing models.

无法推理、低置信度或超过预算时按不区分大小写的关键词子串检索。C# 冷查询按每批八个标签加查询分组，共用超时预算，重复查询只重新算问题向量。Godot 回调一次接收查询和最多 32 个标签。输入和全部标签一起计算预算，换模型时重建缓存。换页或切存档后丢弃旧检索结果。

<a id="media"></a>
## Images and clips / 图像与短视频

[Postcard](../godot/data/edge/image.json) · [Short clip](../godot/data/edge/video.json)

The player builds ship authored fallback **keys**. The game integrating these examples must supply the actual assets. No media model runs by default. `offline` and `intent` suppress rendering. A dedicated media slot allows one in-flight image or clip per client. It never queues a backlog of frames. It does not reserve GPU memory. Run the expensive part on a worker, enforce a device budget and prefer pre-baking on phones.

示例只给出预置素材的键，接入方需提供实际素材。默认不生成图像或视频。纯离线档和语义档跳过渲染。媒体独立占用一个任务槽，不排队积压，不保证 GPU 隔离。移动端优先使用预烘焙资源。

- `prompt` is a plain single line up to 1,024 units. Width and height are each 1–4,096. Seed is a nonnegative signed 32-bit integer. Enforce stricter model-specific shape and memory limits inside the adapter.
- Images use zero or omitted `frames` and `fps`. Video requires 2–600 frames and 1–60 fps, at most 30 seconds. `inputAssetId` can name a reference or a keyframe. `fallbackAssetId` is required. Reject standalone `.` and `..` and all paths or URLs.
- `prompt` 是最长 1,024 单元的单行文本。宽高各 1–4,096，种子为非负 32 位有符号整数。实际显存、分辨率倍数和资源预算由适配器另行限制。
- 图片的帧数和帧率为零或省略。视频 2–600 帧、1–60 fps，总时长最多 30 秒。`inputAssetId` 可指向参考图或首帧。必须填写 `fallbackAssetId`，仅使用资源键。

```csharp
// imageProvider and clipProvider implement IMediaGenerator.
// Their GenerateAsync(MediaPrompt, CancellationToken) returns Task<string>.
var media = new MediaClient(images: imageProvider, videos: clipProvider, timeoutMs: 30000);
var reply = await media.GenerateAsync(request, cancellationToken: sceneToken);
if (!sceneToken.IsCancellationRequested && reply.Id == activeRequestId)
    ShowAsset(catalog.Contains(reply.AssetId) ? reply.AssetId : request.fallbackAssetId);
```

```gdscript
# Each adapter accepts (query: Dictionary, deliver: Callable).
GameCueAI.configure_media(image_worker.submit, video_worker.submit)
var reply := await GameCueAI.generate_media(request)
if not reply.is_empty() and reply.id == active_request_id:
    show_asset(reply.assetId if catalog.has(reply.assetId) else request.fallbackAssetId)
```

Register the asset after validating its type and decoded size, then complete with its key. A syntactically valid key is not proof of registration. Recheck scene, request ID, kind and catalog membership. Use unique job IDs. Local Godot providers call `deliver.call(key)` once or `deliver.call(null)` when a cancelled job drains. On `media_cancelled(id)` ask the worker to stop. Use [thread-safe engine APIs](https://docs.godotengine.org/en/stable/tutorials/performance/thread_safe_apis.html). C# providers return promptly and honor the token. A task ignoring cancellation occupies its local slot until it exits. A remote worker behind a loopback adapter must also bound its own queue.

素材完成后先查类型、解码体积和归属，再登记资源键。显示前复核场景、任务 ID、类型和资源表，未登记就用保底。Godot 适配器结束时调用一次 `deliver.call(key)`。收到 `media_cancelled(id)` 后停止工作，退出时调用 `deliver.call(null)` 释放槽位。C# 回调须迅速返回任务并响应取消。忽略取消的进程内任务在真正退出前仍占用槽位。本机适配服务还需自行限制队列。

### Optional bridge / 可选桥接

```powershell
dotnet bridge/LSM.GameAI.Bridge.dll --media-port 8092 --media-timeout-ms 30000
dotnet cli/GameAI.Cli.dll media godot/data/edge/video.json --media-port 8092
```

The CLI connects directly to the adapter. A game using the bridge sends `POST /v1/media` to port 19771. Both use `POST http://127.0.0.1:8092/v1/media/generate` upstream. Port 8092 is an example, never started by GameCue. The adapter receives exactly `id, kind, prompt, inputAssetId, width, height, seed, frames, fps`. Its JSON response must contain exactly three fields, match the request ID and kind and fit within 4,096 bytes.

CLI 直接连接适配器。经桥接时，游戏请求 19771 上的 `/v1/media`。两者都由开发者显式指定上游端口，示例为 8092，GameCue 不会启动该端口。上游不接收保底键，返回值必须只有以下三个字段，ID 和种类对应原任务，响应最多 4,096 字节。

```json
{"id":"ferry.loop","kind":"video","assetId":"cache.ferry.loop.42"}
```

A [ComfyUI-based adapter](https://docs.comfy.org/development/comfyui-server/comms_routes) could map requests to an approved workflow, wait for its own job, validate and register the output, then return the game key. ComfyUI does not implement this custom endpoint directly. Keep workflows, filesystem paths and model selection under developer control.

若接 ComfyUI，适配层需将请求填入已批准的工作流，跟踪本任务，校验输出并在游戏资源表中登记。原生 ComfyUI 端口不直接支持此协议。不要接受模型或玩家传入的工作流、文件路径、模型选择或远端地址。

**Cancellation / 取消。** C# caller cancellation throws `OperationCanceledException`. Godot `cancel_current()` covers cues, control and search. `cancel_media()` is separate. Cancelled or invalid Godot calls return `{}`. HTTP callers should cancel their request and discard late results. C# 调用方取消时抛出取消异常。Godot 媒体和文本任务分开取消，取消或数据无效返回空字典。HTTP 断连后也要丢弃过期返回。
