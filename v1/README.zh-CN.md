# GameCue AI 1.0.0

[English](README.md) · [引擎接入](engines/README.zh-CN.md) · [首次盲测](evidence/4ab/charts/INDEX.zh-CN.md) · [验收协议](assessment/PROTOCOL.zh-CN.md)

让角色及时回应，允许玩家中途改口，让宿主保留最后决定权。小模型在端侧解释当前输入，场景只提供可感知的对象。更慢的剧情模型可以在后台判断一次表演是否合适。游戏演示只用于理解接口，接入新的关卡、模拟环境或设备后需要重新验收。

**[下载开发包](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer.zip)** · [Windows x64 完整开发包](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer-win-x64.zip) · [试玩与全部下载](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0)

## 先选一个入口

- 在 Godot 或 Unity 里接收玩家请求，先看[接入指南](engines/README.zh-CN.md)。输入开始时撤销旧票，提交时生成预览，确认时重新核对权限。
- 让编程助手协助接入，先解压任一开发包，再把整个 `Developer` 目录交给它。`skills/gamecue-field/SKILL.md` 负责关卡接入和回放，`skills/gamecue-models/SKILL.md` 负责换模，`skills/gamecue-acting/SKILL.md` 负责剧情和手势。
- 需要本地转换工具时，下载 Windows x64 完整版。它不含可任意分发的模型库。把自己有权使用的模型放进 `Models`，先运行 `swap.cmd` 查看计划。[四份固定权重的记录](evidence/model-swap/README.zh-CN.md)
- 想了解效果，查看[1.0.0 回放报告](release/README.zh-CN.md)。两组早期候选版盲测均未通过。正式版在同一批已知数据上复测，部分计时超过目标，尚无新的独立盲测结果。

## 从源码开始

使用 Python 3.11+ 和 .NET 10。以下命令在仓库根目录运行。输出目录须为空且尚未创建。第一次构建会从仓库数据重建内置口令模型，无需下载权重。

```powershell
python -I -B -S -X utf8 v1/build.py --out .artifacts/Developer
python -I -B -S -X utf8 v1/check_kit.py --developer .artifacts/Developer --dotnet
python -I -B -S -X utf8 v1/export.py --developer .artifacts/Developer --out .artifacts/packs --smoke
```

解压后先读开发包内的 `GUIDE.zh-CN.md`。要从源代码重建带原生工具的版本，请参考[故事进程](worker/README.zh-CN.md)与 `v1/export.py --help`。

| 要解决的问题 | 入口 |
|---|---|
| 临时改口、明确回到上一个选择、撤销未确认动作 | [连续对话](sessions/overlay/sessions/README.zh-CN.md) |
| 更新模型后判断哪些缓存还能复用 | [离线计划](adaptation/overlay/SWAP.zh-CN.md) |
| 按剧情决定是否抬手，记录实际可见的姿势 | [角色表演](performance/overlay/performance/README.zh-CN.md) |
| 在 Windows 中离线体验《第三声铃》 | [玩家包与端到端检查](chime/README.zh-CN.md) · [原生工作进程](worker/README.zh-CN.md) |
| 大地图中缩小候选、测量遮挡、同名与移除 | [密度测试](density/README.zh-CN.md) |
| 核查新场景测试，确认没有择优重跑 | [独立复核](assessment/README.zh-CN.md) · [原始数据](evidence/4ab/study/REPORT.md) |

以上源码中的叠加文件需要先组装。文件内部的相对链接以生成后的开发包为准。人类作者为 LSM，测试流程、合成语料、部分代码、图表和文档使用 AI 辅助。[Apache-2.0](../LICENSE) 适用于项目代码，另行打包的引擎及模型保留各自声明。
