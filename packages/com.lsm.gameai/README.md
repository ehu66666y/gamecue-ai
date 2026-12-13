# LSM Game AI

作者 LSM。部分代码、测试和示例使用了 AI 辅助。保留全部权利，见 [LICENSE.md](LICENSE.md)。

在 Unity 的 Package Manager 中用 **Add package from disk** 选择此目录的 `package.json`。核心使用 .NET Standard 2.1，独立于任何模型插件。

1. 导入 **Harbor cues** 示例。将 `HarborExample` 挂到场景对象，将 `harbor.json` 拖入 Harbor。
2. 让按钮调用 `AskFerryman(string)` 或 `AskPorter()`。将 On Line 连到关闭富文本的文本控件。On Decision 只接收候选 ID，执行前检查游戏状态。
3. Local Model 留空即使用预写内容。若已有 LLMUnity 3.0.3，另导入 **LLMUnity local adapter**，配置专属本地 LLMAgent，关闭 Remote、历史保存与 Debug Prompt。把 `LLMUnityModel` 组件拖入 Local Model。
4. 其他推理引擎只需实现 `IGameModel.GenerateAsync`。每次返回最终纯文本，遵守取消和生成预算。每个推理实例共用一个 `GameAIClient`。
5. 低配设备可以实现 `ITextEmbedder`，使用 `new GameAIClient(intents: new IntentMatcher(embedder))` 匹配玩家问法。用 `intent` 事件返回的候选 ID 读取审核过的台词。

本包不附带模型、推理引擎、下载器或网络服务。手机上的预写模式无需联网或端口。
