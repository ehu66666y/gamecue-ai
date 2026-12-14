# GameCue AI

## 0.8 · Unity companion quick start

To try partial observation, install the package below, open **Tools → GameCue AI → Studio → Open Rain Shelter** in an empty test project, then press **Play**. Use **W** to lift the blind and **P** to ask. Choose **1** or **2**, press **C**, then interrupt with **Esc**. [Shelter setup and limits](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/UNITY_RAIN_SHELTER.md) · [Optional model review](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/REVIEW-CLIENTS.md)

The room is an intentionally small teaching example. Its four fixed slots illustrate a control flow. For another game, supply your own verbs, live objects and permissions through [LiveCommands](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/COMMANDS.md) and measure your own workload.

**Start with a new 3D project and an empty scene.** The reference setup uses Unity 2022.3, Windows x64. Pick one install path.

| Package | Installation |
| --- | --- |
| Managed `com.lsm.gameai-0.8.0.tgz` | In Package Manager use **+ → Add package from tarball**. For a source checkout, **Add package from disk** and select this directory's `package.json`. The room runs on authored content with no model. |
| `GameCueAI-Unity-Windows-x64-0.8.0.zip` | Extract outside the project. With Unity closed, copy `Packages/com.lsm.gameai` and the contents of `Assets` into the corresponding folders of a **fresh** project. Keep the project's manifest, settings and the included third-party notices. Stop on any collision. The embedded package replaces the need to install a tarball. |

1. Open **Tools → GameCue AI → Studio**. Click **Create demo room in this scene** once. Select **Mei** to reconnect the panel. Save the scene. The red marker is closer to the player, the blue one closer to Mei.
2. Click **Compare both policies** for “Red, wait, switch to blue”. The comparison runs on object IDs and distances. **Save input + distances** explicitly writes a local JSON file including player text. **Open JSON** recomputes this comparison without running a model or granting a confirmation. These files use the Unity room format.
3. In the Windows kit, **Verify local model files** checks the size and SHA-256 of the declared weights and looks for the plugin. Start **Play** and check the actual status. The first enabled companion loads the shared models in the background. `Offline` keeps authored replies available. The packaged Windows path uses CPU and local files without a server.
4. In Game view try **Near you**. Check the blue preview and press **Esc**. Nothing should move. Try again and confirm. Reset, lock red, then ask for red. Try the stove with wet wood. Both checks must block the effect. Switch the language and phrasing independently. Only the generated test scene opts into scoped phrasing automatically.

The room uses primitive markers. It tests handoff, blocked interactions and a position change at the door. For pathfinding use the Harbor motor on a baked NavMesh. The native bridge and its dependencies are for Windows x64. The model integration has been exercised in Unity's embedded Mono runtime. Editor Play, an exported Unity Player, IL2CPP and physical phones remain unverified.

## 0.8 · 在 Unity 里试用同伴

按下文安装包后，在空白测试工程选 **Tools → GameCue AI → Studio → Open Rain Shelter**，点 **Play**。按 **W** 掀帘、**P** 询问、**1** 或 **2** 选伞、**C** 确认、**Esc** 中断。[雨亭设置和限制](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/UNITY_RAIN_SHELTER.zh-CN.md) · [可选模型复核](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/REVIEW-CLIENTS.zh-CN.md)

这间小屋是刻意简化的教学示例，四个固定槽位用来讲解接入流程。真实项目可通过 [LiveCommands](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/COMMANDS.zh-CN.md) 提供自己的动作、动态物体和权限，再按实际负载验收。

建议用 **Unity 2022.3 的空白 3D 工程**。两种安装方式选一种即可。

- **轻量包**。在 Package Manager 点 **+ → Add package from tarball**，选 `com.lsm.gameai-0.8.0.tgz`。从源码接入可以用 **Add package from disk** 选本目录的 `package.json`。不装模型也能试改口、撤销和确认。
- **Windows x64 完整包**。先把 ZIP 解压到工程外。关闭 Unity，把 `Packages/com.lsm.gameai` 和 `Assets` 下的内容按原目录放入新工程。保留工程自己的 manifest、ProjectSettings 和包内许可文件，遇到同名内容先停下。已经内嵌开发包，无需再装 tgz。

1. 打开 **Tools → GameCue AI → Studio**，点右上角「中文」，点一次「在当前场景创建示例房间」，保存场景。重新选中 Mei 就能让面板跟回这个角色。红色标记离玩家近，蓝色标记离小梅近。
2. 输入「红色，不对，拿蓝色」，点「对比两种判断」。这里用同一组距离和物体 ID 重算两遍。点「保存原句和距离」才会把包含玩家原话的 JSON 写到本地。「导入 JSON」仅供 Unity 房间回看，不能恢复旧确认，重放也不调用模型。
3. 完整包可以先点「校验本地模型文件」核对权重大小、摘要和入口 DLL。按 **Play** 后看实际加载状态。首个启用的同伴在后台加载模型，其他同伴共用。离线模式保留预写回复。Windows 包只用本机 CPU，无需另开服务。
4. 在游戏视图试「离你近」，先看蓝色预览，按 **Esc** 撤销。再次提问并确认，蓝色标记才应移动。重置后锁住红伞再要求拿红伞，或在柴湿时要求生火，均应被拦下。面板和游戏可分别切换语言。示例房间预先打开分句判断，手动挂组件时默认标准模式。

示例用简单几何体演示交付、受阻和在门口定位。寻路请参考 Harbor 的 NavMesh 示例。当前已用 Unity 自带的 Mono 运行时验证真实推理。尚未验证编辑器 Play、导出后的 Unity 游戏、IL2CPP 和手机真机。

### Host integration / 接到自己的场景

`LSM.GameAI` contains portable C#. `LSM.GameAI.Unity` adds the room host and optional controls. The Studio assembly is Editor-only. To drive a different UI, attach **GameCue AI → Companion** without Playground, assign the player, two markers, door, stove and `Components/Dialogue.json`, then call `Prepare()` after assigning permissions or a reviewer. Use the same ticket instance that was on screen when the player clicked.

```csharp
using LSM.GameAI;
using LSM.GameAI.Unity;

// Call on the game thread from a deliberate player confirmation.
static bool HandOver(GameCueCompanion mei, ScopedTurn shown,
    System.Func<Interaction, bool> transferAndCheck)
{
    if (shown == null || shown.Verb != "bring" || transferAndCheck == null) return false;
    if (!mei.Confirm(shown)) return false;
    return mei.Complete(shown, transferAndCheck);
}
```

- Submit text with `Submit`. Subscribe to `Changed` to draw `Current` and clear the UI on null. Call `Stop()` on manual takeover. Wire `CanPerceive` to your visibility rules. Return an empty string from `Check` for an allowed effect and a reason for refusal. Recheck permissions before applying an effect and return true only after verifying it. A changed room invalidates old tickets.
- `Reviewer` runs off the game thread. It can agree with a proposed ID or abstain. Never access Unity objects there. Use `Client` for separate model-backed dialogue requests once loaded. The room retains authored asides. Disable **Auto Load Models** before enabling the host to opt out. The last user releases the shared backend.
- 组件提供一间小屋的四个固定槽位。游戏负责可见性、权限和实际效果。调用 `Submit` 后通过 `Changed` 更新界面，收到空值就清掉旧预览。确认必须传玩家看到的原票据。移动、替换或隐藏目标会令旧票据失效。角色主动接管时调用 `Stop()`。
- 多人争用物体时，请给各角色的 `ScopedTurns` 传入同一个 `InteractionSession`，由宿主维护稳定的 ID、观察版本和代次。示例组件各自持有独立会话。长路径移动应交给游戏控制器。复核函数在工作线程执行，只读候选数据，避免访问场景。对话生成单独通过已加载的 `Client` 调用。

### Rebuild from trusted local inputs / 从已核验的本地资源重建

From a source checkout after building the managed developer archives, use an installed Unity 2022.3 editor, the prepared Windows vendor directory used by the Godot build and a Windows C++ toolchain. See `scripts/unity_native.py` for the input list. These commands run no model downloads. For a previously built overlay, add `--check` to the first command.

```powershell
$editor = 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe'
python scripts/unity_native.py --editor $editor
python scripts/package_unity_kit.py
python scripts/package_unity_kit.py --check
```

在源码目录中先构建托管开发包，再使用已核验的 Windows 库和模型。第一条命令会编译原生桥并在 Mono 里实跑模型，已有目录时请加 `--check` 复验。打包脚本会校验原生清单和 tgz。Unity 包不会自行下载模型。

## 0.6 · Conversations / 话题切换

Load the sample `side_dialogue.json` with `JsonUtility.FromJson<DialogueCatalog>`. Keep a `SideDialogue` instance per character. Only complete options can return `choice`. Never pass the reply text back into a controller. Call `Invalidate()` on scene changes.

从 Harbor 示例读取对话表，按角色建立会话。对话和角色控制相互独立。用当前观察重新测量距离，`Pick` 遇到并列会返回空值，交给玩家决定。

## 0.5 · Dynamic objects / 动态物体

In the Harbor sample add `SceneAffordance` to each interaction point. Provide its ID, verbs, tags, names and wall layers. Filter visibility before calling `InteractionSession.Observe`. Resolve on the game thread with `Affordances.Resolve`. Use `Advance(tick)` every simulation tick. Confirm only after player input. Check `SceneAffordance.Matches` and current permissions in both guards. On arrival call `Settle` with a synchronous callback that checks the actual game effect. Use `Fail` for a blocked path and `Cancel` for manual takeover.

场景内共用一个会话，读档递增代次。角色只能观察宿主授权的对象。根据地形设置遮挡层。角色动作被取消或失败时不要发放物品。模型只协助筛选候选，不能代替游戏回执。完整示例见源码仓库的 `docs/INTERACTIONS.md`。轻量 tgz 不含 Windows 原生推理插件。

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
5. Localize packs with stable IDs, a `language` tag, and translated routes and fallbacks. The SDK defaults to Chinese when the tag is absent. The managed tgz omits the models and native runtime.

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

轻量 tgz 不附带模型、推理引擎、下载器或网络服务。预写模式无需联网或端口。
