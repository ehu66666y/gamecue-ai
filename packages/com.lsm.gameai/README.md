# GameCue AI

## 0.6 · Conversations / 话题切换

Load the sample `side_dialogue.json` with `JsonUtility.FromJson<DialogueCatalog>`. Keep a `SideDialogue` instance per character. Only complete options can return `choice`. Never pass the reply text back into a controller. Call `Invalidate()` on scene changes.

从 Harbor 示例读取对话表，按角色建立会话。对话和角色控制相互独立。用当前观察重新测量距离，`Pick` 遇到并列会返回空值，交给玩家决定。

## 0.5 · Dynamic objects / 动态物体

In the Harbor sample add `SceneAffordance` to each interaction point. Provide its ID, verbs, tags, names and wall layers. Filter visibility before calling `InteractionSession.Observe`. Resolve on the game thread with `Affordances.Resolve`. Use `Advance(tick)` every simulation tick. Confirm only after player input. Check `SceneAffordance.Matches` and current permissions in both guards. On arrival call `Settle` with a synchronous callback that checks the actual game effect. Use `Fail` for a blocked path and `Cancel` for manual takeover.

场景内共用一个会话，读档递增代次。角色只能观察宿主授权的对象。根据地形设置遮挡层。角色动作被取消或失败时不要发放物品。模型只协助筛选候选，不能代替游戏回执。完整示例见源码仓库的 `docs/INTERACTIONS.md`。Unity 包不含 Windows 原生推理插件。

## 0.4 · Review a control suggestion / 多模型动作建议

Pass one to five independent asynchronous `IGameModel` instances to `new ControlPanel(models)`. Call `await panel.ProposeAsync(request, ControlMode.Auto, 34, cancellationToken)`. Fast uses the first adapter. Auto retries disagreement only when there is time. Review requests a second check even after agreement. All passes share one budget. Inspect `FirstVotes`, `ReviewVotes` and `Proposal.IsCurrent(actor, revision)`. A proposal never moves an actor.

允许 1–5 个独立异步适配器。复核采用不同提示和逆序选项。检查提议目标和时效，再由游戏确认执行。Godot 的 GGUF 加载器和训练产物不随 Unity SDK 安装。

## 0.3.0 · Controller, search and local media / 控制、检索和媒体

The packaged Harbor sample includes `GuideMotor.cs` and an `Edge` folder of [bilingual requests](https://github.com/ehu66666y/gamecue-ai/tree/main/godot/data/edge). In a source checkout, use `godot/data/edge`. Load JSON on the main thread. Attach the motor to a dedicated NavMeshAgent on a baked mesh. Call `Begin` before awaiting the decision, `TryApply` with currently valid markers and `Stop` on manual override.

```csharp
var request = JsonUtility.FromJson<ControlRequest>(controlAsset.text);
var suite = JsonUtility.FromJson<ControlChecks>(caseAsset.text);
var report = await suite.RunAsync(client, request, DeploymentTier.Intent, sceneToken);
Debug.Log($"{report.Passed}/{report.Total} · {report.WrongActions} unexpected actions");
```

Use `GameAIClient.SearchAsync` for visible journal or bag entries. Inject `IMediaGenerator` into `MediaClient` to return a local asset ID. [Full examples / 完整示例](https://github.com/ehu66666y/gamecue-ai/blob/main/docs/CONTROL-MEDIA.md).

打包的 Harbor 示例包含 `GuideMotor.cs` 和 `Edge` 请求。源码版样例位于 `godot/data/edge`。先烘焙导航网格。角色请求前调用 `Begin`，返回后用实时路标调用 `TryApply`，手动接管时调用 `Stop`。测试只检查选择，不驱动角色。用 `SearchAsync` 查可见物品和任务，`IMediaGenerator` 对接本地素材生成器。

[English](#english) · [简体中文](#简体中文) · Unity / .NET Standard 2.1

## English

By **LSM**, with partial AI assistance. Licensed under [Apache-2.0](LICENSE.md). See [NOTICE](NOTICE.md) for attribution. Commercial and closed-source games may use this SDK under its terms. Model and runtime licenses apply separately.

1. In Package Manager, choose **Add package from disk** and select `package.json`. For a packaged release use **Add package from tarball**.
2. Import **Harbor cues**. Add `HarborExample` to a scene object, assign `harbor.json` and connect a button to `AskFerryman(string)` or `AskPorter()`. Turn off rich text and check each decision ID against game state.
3. Leave Local Model empty for authored lines. Use `IGameModel` for generation and `ITextEmbedder` for semantic matching. An optional LLMUnity 3.0.3 sample uses a dedicated local agent with remote mode, prompt logging and history disabled.
4. For packaged files parse `bundle.json` with `JsonUtility.FromJson<GameBundle>` and await `bundle.OpenAsync(directory, adapter)`. Supply your own `IBundleRuntime` and a directory of extracted local files. The loader checks size and SHA-256 before opening each model. The host owns native resources, cancellation and teardown.
5. Localize packs with stable IDs, a `language` tag, and translated routes and fallbacks. The SDK defaults to Chinese when the tag is absent. No model or native runtime is included.

## 简体中文

作者 LSM。部分代码、测试和示例使用了 AI 辅助。采用 [Apache-2.0](LICENSE.md) 许可，署名见 [NOTICE](NOTICE.md)。遵守许可即可用于收费和闭源游戏。模型和运行库各自适用独立条款。

在 Unity 的 Package Manager 中用 **Add package from disk** 选择此目录的 `package.json`。核心使用 .NET Standard 2.1，独立于任何模型插件。

1. 导入 **Harbor cues** 示例。将 `HarborExample` 挂到场景对象，将 `harbor.json` 拖入 Harbor。
2. 让按钮调用 `AskFerryman(string)` 或 `AskPorter()`。将 On Line 连到关闭富文本的文本控件。On Decision 只接收候选 ID，执行前检查游戏状态。
3. Local Model 留空即使用预写内容。若已有 LLMUnity 3.0.3，另导入 **LLMUnity local adapter**，配置专属本地 LLMAgent，关闭 Remote、历史保存与 Debug Prompt。把 `LLMUnityModel` 组件拖入 Local Model。
4. 其他推理引擎只需实现 `IGameModel.GenerateAsync`。每次返回最终纯文本，遵守取消和生成预算。每个推理实例共用一个 `GameAIClient`。
5. 低配设备可以实现 `ITextEmbedder`，使用 `new GameAIClient(intents: new IntentMatcher(embedder))` 匹配玩家问法。用 `intent` 事件返回的候选 ID 读取审核过的台词。

6. 随包模型用 `JsonUtility.FromJson<GameBundle>` 读取 `bundle.json`，调用 `await bundle.OpenAsync(directory, adapter)`。由游戏提供 `IBundleRuntime` 和已落盘的模型目录，加载前逐项校验大小和 SHA-256。游戏负责取消任务和释放原生资源。
7. 多语言包使用相同 ID，按语言设置 `language`、匹配标签、正文和保底句。省略语言时沿用中文。

本包不附带模型、推理引擎、下载器或网络服务。手机上的预写模式无需联网或端口。
