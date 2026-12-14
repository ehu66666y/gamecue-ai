# GameCue AI · Developer tools / 本地工具包

## Try it without a model / 无模型试用

The CLI, bridge and SDK run independently of the optional [review host](docs/REVIEW.md). These examples are deliberately small teaching aids. Use [WorldCheck](docs/WORLDCHECK.md) from the Fit kit to measure your own scenes and cancellations before shipping. The Windows Full player runs without these developer tools.

本包提供 .NET 命令行、桥接与 SDK。[复核服务](docs/REVIEW.zh-CN.md)按需启动。这里的小例子只帮助理解和接入。发版前请用 Fit 包里的 [WorldCheck](docs/WORLDCHECK.zh-CN.md) 验证自己的关卡、撤回和误选。Windows Full 玩家包无需安装这些工具。

```powershell
dotnet cli/GameAI.Cli.dll control godot/data/edge/control.json
dotnet cli/GameAI.Cli.dll search godot/data/edge/search.en.json
dotnet cli/GameAI.Cli.dll media godot/data/edge/image.json
dotnet cli/GameAI.Cli.dll media godot/data/edge/video.json
dotnet cli/GameAI.Cli.dll play godot/data/edge/gameplay.en.json
dotnet cli/GameAI.Cli.dll check-control godot/data/edge/control.json godot/data/edge/checks.json --tier offline
```

Expect stationary control, literal search (possibly empty) and fallback keys. The last command checks the offline policy, including stop phrases. Use [the command guide](docs/COMMAND-CHECKS.md) to test a real model. See [adapter contracts](docs/CONTROL-MEDIA.md) and [72 local use cases](docs/ON-DEVICE.md).

默认停步、关键词查找和预置素材键。检索可能为空。最后一条验证无模型行为和停步词。[复测实际模型](docs/COMMAND-CHECKS.md) · [适配器约定](docs/CONTROL-MEDIA.md) · [72 项本地用途](docs/ON-DEVICE.md)

## Optional review / 可选复核

[Qualify a reviewer on your own scenes](docs/REVIEW-QUALIFY.md) · [用自己的场景评测复核模型](docs/REVIEW-QUALIFY.zh-CN.md)

For an agent, start with [the review Skill](skills/gamecue-review/SKILL.md). Keep the three files in `review-host/` together. Use the .NET 10 SDK or ASP.NET Core Runtime 10 on a trusted machine. The host defaults to disabled. Keep credentials out of players. See the [local GGUF setup](docs/LOCAL-REVIEW.md), [engine clients](docs/REVIEW-CLIENTS.md) and [six example outcomes](docs/COORDINATION.md).

给智能体接入时可直接使用[复核 Skill](skills/gamecue-review/SKILL.md)。请保留 `review-host/` 里的三个文件，在可信主机上使用 .NET 10 SDK 或 ASP.NET Core Runtime 10。复核默认关闭，密钥不得打进玩家包。参见[本机 GGUF](docs/LOCAL-REVIEW.zh-CN.md)、[引擎客户端](docs/REVIEW-CLIENTS.zh-CN.md)和[六种结果示例](docs/COORDINATION.zh-CN.md)。

## English

By LSM. AI assisted with refining the test workflow, illustrations and parts of the code. Licensed under [Apache-2.0](LICENSE). See [NOTICE](NOTICE) for attribution. This developer archive includes a .NET Standard 2.1 SDK, CLI, loopback bridge and examples. Models and native runtimes are distributed separately. Install the .NET 10 SDK on a development machine or use the corresponding .NET and ASP.NET Core 10 runtimes.

```powershell
dotnet cli/GameAI.Cli.dll validate godot/data/ferry.en.json
dotnet cli/GameAI.Cli.dll play godot/data/ferry.en.json --tier offline
dotnet bridge/LSM.GameAI.Bridge.dll
```

The last command starts a local developer service. Use Ctrl+C to stop it. `--tier auto` uses only configured providers. `--tier intent` assumes an embedding service called `game-intent` on port 8081. `--tier generate` adds `game-chat` on port 8080. Use `--model` and `--embed-model` to change names. For a standalone player use the Windows game archive.

## 简体中文

作者 LSM。开发过程部分使用 AI 辅助。采用 [Apache-2.0](LICENSE) 许可，详见 [作者声明](AUTHORS.md) 与 [NOTICE](NOTICE)。

此包不含模型和运行时。命令行使用 .NET 10 运行时，HTTP 桥接使用 ASP.NET Core 10 运行时。已安装 .NET 10 SDK 的开发机可以直接运行两者。Unity 项目可单独使用同版本的 `com.lsm.gameai-*.tgz`。

解压后从本目录运行以下命令。前两条无需模型，第三条会启动本机接口，按 Ctrl+C 停止。

```powershell
dotnet cli/GameAI.Cli.dll validate packages/com.lsm.gameai/Samples~/Harbor/harbor.json
dotnet cli/GameAI.Cli.dll play packages/com.lsm.gameai/Samples~/Harbor/harbor.json
dotnet bridge/LSM.GameAI.Bridge.dll
```

已有本地聊天服务时使用 `dotnet bridge/LSM.GameAI.Bridge.dll --model game-chat --upstream-port 8080`。只做意图匹配时使用 `dotnet bridge/LSM.GameAI.Bridge.dll --embed-model game-intent --embed-port 8081`。两个后端可以同时配置。

| 路径 | 用途 |
| --- | --- |
| `sdk/netstandard2.1/LSM.GameAI.dll` | C# 游戏进程内接口，不要与 Unity 源码包重复导入 |
| `cli/` 和 `bridge/` | 桌面工具，运行时保留同目录依赖 |
| `examples/` | Godot 4、Python 和低配意图匹配示例 |
| [接入指南](docs/INTEGRATION.md) | 源码命令的 `dotnet run --project tools/GameAI.Cli --` 换成本包的 `dotnet cli/GameAI.Cli.dll`，桥接命令同理 |
| [接口约定](docs/API.md) · [OpenAPI](docs/openapi.json) | JSON 结构、错误与回退 |
| [选型说明](docs/MODELS.md) | 模型来源、体积与测试建议 |
