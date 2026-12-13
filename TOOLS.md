# LSM Game AI 本地工具包

作者 LSM。开发过程部分使用 AI 辅助，保留全部权利。详见 [作者声明](AUTHORS.md) 和 [LICENSE](LICENSE)。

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
