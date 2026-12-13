# 更新记录

## [0.3.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0) · 2026-12-13

- NPC control with a game-owned action table, revision checks, immediate stop phrases and bilingual regression cases. 角色控制加入允许动作表、过期检查、停步词和中英文发版测试。
- Ranked search for visible items, quests and journal entries, with literal fallback. 背包、任务和日志支持向量检索及关键词保底。
- Godot Guide and Bag modes, Unity NavMesh example and seven localized event samples. 渡口新增带路和行囊，另有 Unity 导航组件与七组双语事件。
- Optional image and video adapters with independent cancellation, deadlines and authored assets. 图像与短视频接口使用独立并发槽和预置素材，不含生成模型。
- New v1 bridge routes, CLI commands, OpenAPI schemas and an on-device use case guide. 新增本机接口、工具命令、协议和 72 项端侧应用清单。
- Separate [benchmark archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.3.0/GameCueAI-benchmarks-0.3.0.zip) with offline charts, measurements, failure cases and the chart builder. 独立附加包收录离线图表、实测数据、失败样例和重绘脚本。

## 0.2.1 · 2026-12-13

- LSM 选择 Apache-2.0 作为 GameCue AI 原创代码、示例和文档的许可。附上完整 LICENSE 和 NOTICE，保留作者与 AI 辅助声明。
- 更新 Godot、Unity、.NET、OpenAPI 和 Windows 玩家包的许可信息。原有模型与运行库继续使用各自许可。0.2.0 及更早版本的历史归档保持原样。

## 0.2.0 · 2026-12-13

- 项目改名为 GameCue AI，保留 `LSM.GameAI` 命名空间、Unity 包 ID 和 v1 接口。作者 LSM，部分开发使用 AI 辅助。此版本发布时保留全部权利。
- 新增 Godot 插件、中英双语《北湾渡口》、Windows x64 原生 CPU 适配器、内嵌或同目录模型导出与缓存修复测试。
- 默认按生成、语义匹配、预写内容逐级选择。增加事件语言、审核台词路由、实际档位、降级原因，以及 C# 随包模型接口。
- 增加开发包、双语 README、选型对标、许可差异和验证记录。权重、原生运行库和玩家包不进 Git。

## 0.1.0 · 2026-12-13

首个本地版本，由 LSM 制作，部分工作使用 AI 辅助。

- 统一对话、事件短句、提示、摘要、候选动作、意图匹配和自定义文本事件。
- 支持无模型运行、C# 进程内适配，以及本机 Chat Completions 和 Embeddings 服务。
- 引入超时、取消、单实例限流、迟到结果丢弃、候选 ID 校验和低置信度回退。
- 提供内容包校验、离线预生成草稿、响应时间统计、Unity 包、Godot 和 Python 调用示例。
- 提供零第三方包依赖的测试、GitHub Actions 检查与本地打包脚本。
