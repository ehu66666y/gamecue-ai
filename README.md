# LSM Game AI

**一份游戏事件，可以用预写台词、中文意图匹配或本地模型来回答。**

作者 **LSM** · 版本 **0.1.0** · [部分内容使用 AI 辅助](AUTHORS.md) · [暂时保留全部权利](LICENSE)

[快速试跑](#快速试跑) · [接入游戏](docs/INTEGRATION.md) · [接口约定](docs/API.md) · [模型选择](docs/MODELS.md) · [OpenAPI](docs/openapi.json) · [构建与验证](CONTRIBUTING.md)

玩家问摆渡人“多给两枚铜钱，能赶上船吗？”游戏知道末班船已经离港，可以让本地模型用摆渡人的口吻回答。模型超时、忙碌或输出不合规时，游戏直接显示预写台词“钱收回去。潮水都掉头了，去客栈睡一晚吧。”

## 选一条适合设备的路径

| 想要的效果 | 需要的部分 | 随游戏分发的内容 |
| --- | --- | --- |
| 老手机也能玩，内容可逐句审核 | 开发机 `bake` 生成草稿，人工校对，游戏离线读取 | 预写内容，不需要模型 |
| 玩家能自由输入，回答仍由作者控制 | `intent` 匹配候选问法，游戏按 ID 选台词 | 小型向量模型、运行时、已审核台词 |
| 闲聊、短句、提示随场景变化 | `IGameModel` 或兼容 Chat Completions 的本机服务 | 对话模型、运行时、预写后备内容 |
| 游戏有多语言或多种引擎 | C# 进程内调用，或原生客户端走本机 JSON 接口 | 只带目标平台需要的部分 |

首选的低配路线是 **BGE-small-zh-v1.5 + 预写台词**。需要即时生成中文对白时先试 **Qwen3.5-0.8B 非思考模式**。候选权重来源、文件体积与限制见[选型表](docs/MODELS.md)。本项目提供接口、运行控制和开发工具，不自制模型、不自动下载权重、不接云端服务。

## 快速试跑

仓库使用 .NET 10 SDK。以下命令不需要安装模型、启动服务器或配置 API 密钥。

```powershell
dotnet build GameAI.sln -c Release
dotnet run --project tools/GameAI.Cli -c Release --no-build -- play "packages/com.lsm.gameai/Samples~/Harbor/harbor.json"
```

其中一条结果如下。耗时随设备而变。

```json
{"id":"harbor.porter","text":null,"choiceId":"cover","source":"fallback","reason":"offline","elapsedMs":0}
```

想试跨引擎调用，另开一个终端执行第二条命令。桥接只监听 `127.0.0.1`，按 Ctrl+C 关闭。

```powershell
dotnet run --project src/LSM.GameAI.Bridge -c Release --no-build
python examples/python/game_ai.py
```

已有本地运行时的开发者，可以[连接模型、生成台词草稿或测量 P50 和 P95](docs/INTEGRATION.md)。游戏内嵌时不必启动桥接服务。

使用打包好的 ZIP 时请看[桌面工具包用法](TOOLS.md)。Unity 可以直接导入同版本的 tgz。

## 事件怎么接

```csharp
using LSM.GameAI;

var client = new GameAIClient();
var reply = await client.RunAsync(new GameCue
{
    id = "harbor.last_ferry",
    kind = GameTask.Dialogue,
    persona = "摆渡人阿岑，说话简短。",
    context = "末班船已离岸，天亮才有下一班。",
    input = "我现在还能过河吗？",
    fallback = "潮退了，明早再来吧。"
});
Console.WriteLine(reply.Text);
```

将已接好的 `IGameModel` 交给 `new GameAIClient(model, GameProfile.Pocket)` 即可启用生成。文字任务读取 `Text`，选项任务读取 `ChoiceId`。一个模型实例共用一个客户端。

| 事件 | 在游戏里可以做什么 | 接口交付 |
| --- | --- | --- |
| `dialogue` | NPC 对话、队友回应、摊主答疑 | 单行文字 |
| `bark` | 看见下雨、拾到物品、进入新地区时的短句 | 短文本 |
| `hint` | 玩家多次失败后，根据现有线索给下一步提示 | 单行文字 |
| `recap` | 旅程日志、回归玩家的前情提要 | 一段摘要 |
| `choice` | 从合法的表情、动作或路线中选一项 | 候选 ID |
| `intent` | 听懂“几点开船”和“下一班是什么时候”属于同一问题 | 候选 ID，分数不足会回退 |
| `custom` | 告示、物品来历、短文本改写 | 作者定义的单行文本 |

**游戏始终掌握状态。** 模型无法直接改写背包、任务、存档或经济数值。程序只接收文本或候选 ID，执行前由游戏验证当下条件。模型返回的台词仍可能与事实不符，关键剧情使用审核过的内容。

## 工程入口

| 路径 | 内容 |
| --- | --- |
| [Unity 包与 C# 核心](packages/com.lsm.gameai/) | .NET Standard 2.1，无第三方托管依赖，进程内推理接口与超时控制 |
| [渡口内容示例](packages/com.lsm.gameai/Samples~/Harbor/harbor.json) · [低配问答](examples/pocket/) | 生成任务和向量匹配任务 |
| [LLMUnity 适配示例](packages/com.lsm.gameai/Samples~/LLMUnity/LLMUnityModel.cs) | 可选，使用独立的本地 LLMAgent |
| [本机模型适配器](src/LSM.GameAI.Local/) | 兼容 `/v1/chat/completions` 和 `/v1/embeddings` |
| [HTTP 桥接](src/LSM.GameAI.Bridge/) · [Godot 4](examples/godot/game_ai.gd) · [Python](examples/python/game_ai.py) | 原生跨引擎调用 |
| [命令行](tools/GameAI.Cli/) · [回归测试](tests/) | validate、play、bake、bench 和接口测试 |

## 当前验证范围

Windows 下实测了 .NET 构建、离线内容、进程内接口、真实本机 HTTP 通信、测试后端、超时与回退，以及打包后的命令行。Unity 2022.3 的编译器和引擎程序集通过了核心库、渡口组件及编辑器测试脚本的编译检查。配套 Mono 环境运行了离线、调度、超时和向量匹配的托管测试。

尚未用真实权重评测模型质量。Unity 编辑器场景、可选 LLMUnity 插件、Godot 运行和 Android / iOS 设备仍待实测。仓库中的 GitHub Actions 用于推送后的多平台检查。

---

**LSM Game AI** provides engine-independent game cues, optional local inference and reviewed fallbacks. Authored by **LSM** with partial AI assistance. All rights reserved. No model weights or inference engines are bundled.
