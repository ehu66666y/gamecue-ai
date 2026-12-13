# 把接口接进游戏

[Control, search, image and video / 角色、检索、图片与视频](CONTROL-MEDIA.md) · [Check a replacement model / 更换模型后复测](COMMAND-CHECKS.md) · [On-device guide / 单机端侧清单](ON-DEVICE.md)

给玩家交付时，优先使用游戏进程内加载。源码仓库的 `docs/BUNDLING.md` 说明 Godot 直接打包、Unity 启动接口与平台差异。以下内容用于开发机调试、内容制作和跨语言接入。手机里的 127.0.0.1 指手机自己，不能指向开发电脑。

`play` 与桥接服务默认 `--tier auto`，只启用明确指定的模型。`--tier offline` 忽略推理后端，`--tier intent` 默认使用 `game-intent`（8081），`--tier generate` 另启用 `game-chat`（8080）。用 `--model`、`--embed-model`、`--upstream-port`、`--embed-port` 替换别名和端口。这些命令不会代为启动模型服务。

## 1. 准备内容

每个事件都先写好可直接使用的 `fallback`。在角色开口、进入触发区或任务阶段变化时调用一次。不要在每帧更新中发起推理。把游戏存档中已经确认、且该角色有权知道的少量事实写进 `context`，玩家发言放进 `input`。

从仓库根目录运行以下 PowerShell 命令。需要 .NET 10 SDK，工程没有外部 NuGet 包。

```powershell
$pack = 'packages/com.lsm.gameai/Samples~/Harbor/harbor.json'
dotnet run --project tools/GameAI.Cli -- validate $pack
dotnet run --project tools/GameAI.Cli -- play $pack
```

每条记录会标明来源。未配置模型时看到 `fallback / offline` 是正常结果。输入格式错误时先修正内容。命令行校验不等同于模型质量检查。

## 2. 选择推理后端

以下命令假设你已单独准备好对应运行时和权重。无需运行任何未使用的后端。模型建议见 [选型与校验](MODELS.md)。

### 生成中文对话

示例使用 [llama.cpp 的本地服务](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)。选用支持对应模型架构和参数的构建，将 GGUF 放在本机未跟踪的 models 目录。

```powershell
llama-server -m "models/Qwen3.5-0.8B-Q4_K_M.gguf" --alias game-chat --host 127.0.0.1 --port 8080 --parallel 1 -c 2048 --reasoning off
```

让这个进程保持运行，在另一个终端调用。

```powershell
$pack = 'packages/com.lsm.gameai/Samples~/Harbor/harbor.json'
dotnet run --project tools/GameAI.Cli -- play $pack --model game-chat --profile standard
dotnet run --project tools/GameAI.Cli -- bench $pack --model game-chat --rounds 5
```

已有 [Ollama 本地服务](https://docs.ollama.com/api/openai-compatibility)时，可用 `--model qwen2.5:0.5b --upstream-port 11434`。模型名应与本地已安装的模型一致。接口只发送到回环地址，但外部运行时本身也要配置为本地推理，避免使用云端别名或转发代理。

### 只识别玩家的意图

向量模型独立运行。下面的程序使用中文 BGE，按句向量做匹配。

```powershell
llama-server -m "models/bge-small-zh-v1.5-q8_0.gguf" --alias game-intent --host 127.0.0.1 --port 8081 --embedding --pooling cls -c 512
```

在另一个终端运行以下示例。

```powershell
dotnet run --project tools/GameAI.Cli -- play examples/pocket/intent.json --embed-model game-intent
dotnet run --project tools/GameAI.Cli -- bench examples/pocket/intent.json --embed-model game-intent --rounds 10
```

示例的 `choiceId` 对应 `examples/pocket/lines.json` 里的台词 ID。匹配服务离线或分数不足时读 `clarify`，让 NPC 追问。不要把 ID 直接拼接成文件名或脚本名。

在已引用 `LSM.GameAI.Local` 的 .NET 10 程序中可以完全跳过桥接进程，直接使用上述本机服务。

```csharp
using LSM.GameAI;
using LSM.GameAI.Local;

var intents = GameJson.ReadPack("examples/pocket/intent.json");
var lines = GameJson.ReadPack("examples/pocket/lines.json");
using var model = new LocalEmbedder("game-intent", 8081);
var client = new GameAIClient(intents: new IntentMatcher(model));
var cue = intents.Get("dock.intent");
cue.input = "渡一趟要多少铜钱？";
var match = await client.RunAsync(cue);
Console.WriteLine(lines.Get(match.ChoiceId).fallback);
```

手机应用内可以把 `LocalEmbedder` 换成实现 `ITextEmbedder` 的本机组件，用相同分词器、模型和池化方式为玩家与标签编码。这样不需要 HTTP。Unity 包只提供向量接口与匹配算法，未附带 ONNX、分词器或 BGE 原生加载器。

### 把内容提前装进游戏

```powershell
$pack = 'packages/com.lsm.gameai/Samples~/Harbor/harbor.json'
dotnet run --project tools/GameAI.Cli -- bake $pack harbor.draft.json --model game-chat
dotnet run --project tools/GameAI.Cli -- play harbor.draft.json
```

`bake` 逐条生成文本事件的台词草稿，跳过 choice 和 intent，不覆盖已有文件。要求新文件名以 `.draft.json` 结尾。任何一条生成失败都不会交付部分草稿。草稿保留输入字段，只用虚构或已脱敏数据，发布前人工核对剧情事实、分支条件与措辞，再将定稿另存为正式内容包。对高度开放的玩家提问，应准备中性的兜底句，避免错误复用某个具体问题的回答。

命令退出码为 0 表示成功，2 表示参数、内容或文件错误，3 表示启用模型后存在回退，130 表示用户取消。`bench` 只按预热后的正式轮次计算退出码。`play` 与 `bake` 会把台词写到终端，`bench` 只输出统计。

## 3. Unity 与其他 C# 引擎

Unity 在 Package Manager 选择 **Add package from disk** 并指定 `packages/com.lsm.gameai/package.json`。也可用 **Add package from tarball** 导入构建产生的 tgz。二选一，避免同时引入相同类型的 DLL。其他 C# 引擎可以引用 `src/LSM.GameAI/LSM.GameAI.csproj` 或构建出的 .NET Standard 2.1 DLL。

1. 导入 Harbor cues 示例。把 `HarborExample` 挂到一个场景对象，拖入 `harbor.json`。把 On Line 绑定到关闭富文本的 UI，把 On Decision 绑定到候选动作处理函数。用按钮调用 `AskFerryman(string)` 或 `AskPorter()`。
2. 留空 Local Model 验证离线路径。已经接入 [LLMUnity](https://github.com/undreamai/LLMUnity) 的工程可以另导入 LLMUnity local adapter 示例。示例对照 3.0.3 的接口编写，要求专用本地 LLMAgent，关闭 Remote、Debug Prompt、历史文件保存。设置本地 LLM 和模型后，将 LLMAgent 拖到 `LLMUnityModel`，再把这个组件拖到 HarborExample 的 Local Model。
3. 模型先在安全的加载阶段预热，不要等玩家点击剧情才加载。根据运行时要求设置上下文、线程、Android 架构和 iOS 插件。低配从单并发、短输入、较低线程数开始，检查操作系统内存压力。
4. 每个推理实例共用一个客户端。切场景时取消旧请求。Unity API 从主线程调用，耗时计算交给后端的异步 API。阻塞式原生函数只有在允许工作线程调用时才可使用 `DelegateModel.FromBlocking`。

接自己的运行时可以实现 `IGameModel`，或把一个已存在的异步方法交给 `new DelegateModel(方法名)`。方法签名为 `Task<string> 方法名(ModelPrompt prompt, CancellationToken token)`。返回最终一句话或候选 ID。实现应立即返回 Task 并响应取消。超时后若原生库还在计算，接口会丢弃迟到结果并保持忙碌，避免在同一实例上堆积工作。无限挂起的后端需要由宿主回收。

## 4. Godot、Python 和其他原生客户端

按需选一条命令。第一条只验证桥接，第二条同时配置两个本机后端，也可以只保留其中一组。

```powershell
dotnet run --project src/LSM.GameAI.Bridge
dotnet run --project src/LSM.GameAI.Bridge -- --model game-chat --embed-model game-intent
```

另开终端运行 `python examples/python/game_ai.py`，或者从游戏发送 [API 约定](API.md)中的 JSON。可用如下命令检查。

```powershell
Invoke-RestMethod 'http://127.0.0.1:19771/v1/health'
$cue = @{ id='dock.status'; kind='bark'; context='涨潮了'; fallback='当心脚下！' }
$bytes = [Text.Encoding]::UTF8.GetBytes(($cue | ConvertTo-Json -Compress))
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:19771/v1/run' -ContentType 'application/json' -Body $bytes
```

Godot 4 把 `examples/godot/game_ai.gd` 挂到名为 GameAI 的子节点。以下代码放在它的父节点。正式项目把 fallback 保存在游戏本地。客户侧超时应略大于服务端档位的超时。

```gdscript
func ask_ferryman(question: String) -> void:
    var result: Dictionary = await $GameAI.run_cue({
        "id": "dock.ferry", "kind": "dialogue",
        "context": "船已离港。", "input": question,
        "fallback": "今天没船了，明早再来。"
    })
    $Label.text = result.text
```

接口只绑定本机，不直接面向远端玩家。联机游戏由权威端决定行为结果，再将结果同步给客户端。不要让每台玩家设备各自推理决定共享状态。
