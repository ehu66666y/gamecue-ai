# GameCue AI 1.0 开发版

[English](README.md) · [引擎接入](engines/README.zh-CN.md) · [首次新场景盲测](evidence/4ab/charts/INDEX.zh-CN.md) · [验收协议](assessment/PROTOCOL.zh-CN.md)

让角色及时回应，允许玩家中途改口，让宿主保留最后决定权。小模型在端侧解释当前输入，场景只提供可感知的对象。更慢的剧情模型可以在后台判断一次表演是否合适。游戏演示只用于理解接口，接入新的关卡、模拟环境或设备后需要重新验收。

**RC1 未通过发布验收。** 八个新场景共 704 条合成对话，三端各答对 657 条，识别 112/112 次撤销，出现 5 次错提议。不能据此开启自动确认。正式版下载仍指向 [0.9.7](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7)。

## 从源码开始

使用 Python 3.11+ 和 .NET 10。以下命令在仓库根目录运行。输出目录须为空且尚未创建。第一次构建会从仓库数据重建内置口令模型，无需下载权重。

```powershell
python -I -B -S -X utf8 v1/build.py --out .artifacts/Developer
python -I -B -S -X utf8 v1/check_kit.py --developer .artifacts/Developer --dotnet
python -I -B -S -X utf8 v1/export.py --developer .artifacts/Developer --out .artifacts/packs --smoke
```

打开生成目录的 `GUIDE.zh-CN.md`。让开发助手读取 `skills/gamecue-field/SKILL.md`，需要换模型时读取 `skills/gamecue-models/SKILL.md`，需要接入角色动作时读取 `skills/gamecue-acting/SKILL.md`。三个入口都依赖同一目录内的文档，建议保留整个开发包。

| 要解决的问题 | 入口 |
|---|---|
| 临时改口、明确回到上一个选择、撤销未确认动作 | [连续对话](sessions/overlay/sessions/README.zh-CN.md) |
| 更新模型后判断哪些缓存还能复用 | [离线计划](adaptation/overlay/SWAP.zh-CN.md) |
| 按剧情决定是否抬手，记录实际可见的姿势 | [角色表演](performance/overlay/performance/README.zh-CN.md) |
| 在 Windows 中离线体验《第三声铃》 | [玩家包与端到端检查](chime/README.zh-CN.md) · [原生工作进程](worker/README.zh-CN.md) |
| 大地图中缩小候选、测量遮挡、同名与移除 | [密度测试](density/README.zh-CN.md) |
| 核查新场景测试，确认没有择优重跑 | [独立复核](assessment/README.zh-CN.md) · [原始数据](evidence/4ab/study/REPORT.md) |

以上源码中的叠加文件需要先组装。文件内部的相对链接以生成后的开发包为准。人类作者为 LSM，测试流程、合成语料、部分代码、图表和文档使用 AI 辅助。[Apache-2.0](../LICENSE) 适用于项目代码，另行打包的引擎及模型保留各自声明。
