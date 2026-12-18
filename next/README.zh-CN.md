# GameCue AI · 1.0 开发工具包

[English](README.md) · [AI 接入技能](Developer/skills/gamecue-field/SKILL.md) · [换模型技能](Developer/skills/gamecue-models/SKILL.md) · [验收记录](TESTING.zh-CN.md) · [稳定版 SDK](../README.zh-CN.md)

> “别碰港口铜钟，换成敲响另一口铜钟。”

角色只看得到两口钟时，即使港口铜钟更近，也应预览敲响礁石铜钟。如果有三口同名的钟，应当先问清楚。玩家随后说“不，整个任务取消”，刚才的提案就应撤下。只有游戏能提交世界状态的变更。

这里是 **1.0 开发者预览 9**，与 [v0.9.5](../preview/README.zh-CN.md) 分开维护。请用空项目接入，避免重复加载程序集和插件。保留玩家确认步骤。

## 先试 24 段对话

准备 Python 3.11 或更高版本和 .NET 10 SDK。在干净的仓库根目录执行以下两条命令。

```sh
python -X utf8 -I -B -S next/build.py --out .artifacts/edge10
python -X utf8 -I -B -S .artifacts/edge10/order_check.py --out .artifacts/bells.json
```

第一条根据仓库里的示例重建小型语言分类器，验证开发包并写入新目录。第二条在本地运行[两口钟教程](Developer/ORDER.zh-CN.md)。重跑时换一个新目录和报告文件名。源码目录省略了生成的模型文件，接入游戏请用构建出来的目录。这两步无需外部服务、API 密钥或游戏引擎。

| 目标 | 从构建好的目录开始 |
| --- | --- |
| 接入 Godot 4.8 | 将 `DevKit/Godot` 内的两个目录复制到空项目。打开 `samples/gamecue_desk.tscn`，按 **F6**。导出时包含 `addons/gamecue_reader/speech.bin`。 |
| 接入 Unity 2022.3 | 把 `DevKit/CSharp` 复制到 `Assets`。在空物体上添加 **GameCue → Stock Desk**。详见[场景设置](Developer/DevKit/START.zh-CN.md)。 |
| 换成自己的关卡 | 在[教学数据](Developer/field/README.zh-CN.md)副本中替换别名、实例代次和可见对象。要测试目标消失，请[打开 Stock Desk](Developer/DevKit/START.zh-CN.md)，显示线轴架，预览并确认目标，在贴签前隐藏线轴架。再次显示时，必须重新预览。 |
| 给角色设一个习惯 | 运行[第三声铃](Developer/habits/play/README.zh-CN.md)或连接 [Unity 骨骼](Developer/habits/unity/README.zh-CN.md)。本地配置会提议一个动作或跳过这句，剧情模型可以否决动作。只给游戏实际呈现的动作或静止状态[记录回执](Developer/habits/retention/README.zh-CN.md)。 |
| 更换模型 | 查看[自动复用规则](Developer/ADAPT.zh-CN.md)。将可信且受支持的模型数据放入 `Models/`，用 `python -X utf8 -I -B -S adapt.py --plan --lang zh` 预览计划。源码构建不附带外部推理和转换工具。 |

## 角色能知道什么

只传入角色能感知的内容。解析器从当前词表中找动作与物体，按**玩家说出的顺序**理解“前一个”和“后一个”。引文不能授予权限。物体身份、可用状态、版本与执行回执始终由游戏复核。取消待执行的请求，不能自动逆转已经发生的效果。

在具身仿真环境中，可以用同一套接口连接局部观察、动作提案与执行结果回传。在自己的场景中分别测试遮挡、超时、高负载和人工接管。真实设备还需要独立的安全联锁。

## 请求模型复核

Stock Desk 使用 `CommandPort` 和本地 GC09 读句器。启动[复核服务](../docs/REVIEW.zh-CN.md)不会自动接入这条路径。要请求复核，请按[宿主示例](../docs/COORDINATION.zh-CN.md)接入。`ReviewCoordinator` 另用 `LiveCommands` 解析输入，只接受自己当前这一轮的结果。经许可后，可将当句和公开候选项经复核服务发给本机模型、局域网服务器或已配置的在线服务。丢弃迟到的回复，游戏执行前仍须玩家重新确认。

## 试用另一款剧情模型

在 Windows x64 上用配套运行库和适配器[准备剧情工作进程](Developer/autostory/README.zh-CN.md)。在 PowerShell 中将 `$story` 设为准备好的 `GameCueStory` 目录路径，`$pin` 设为可信构建记录中的**清单** SHA-256。使用前面构建的原始开发包，在仓库根目录运行，输出请用新目录。

```powershell
python -X utf8 -I -B -S next/stage_story.py --kit .artifacts/edge10 --story $story --manifest-sha256 $pin --out .artifacts/story-demo
```

[脚本](stage_story.py)复核工作进程目录，将已核验的程序摘要写入示例副本，生成 `binding.json`。这一步不运行推理。示例位于 `.artifacts/story-demo`。两种引擎导出时均将 `GameCueStory` 目录放在游戏可执行程序同级。

- 在 **Godot** 中导入 `Godot/project.godot`，按 **F5**。`GameCueStory` 与 `Godot` 目录保持同级。
- 在 **Unity** 中，将 `CSharp` 复制到 `Assets` 内，`GameCueStory` 放在 `Assets` 同级。按[灯笼铺教程](Developer/DevKit/acting_unity/README.zh-CN.md)设置角色。
- 要用刚核验的工作进程运行**《第三声铃》**，将 `$godot` 设为 Godot 4.8 控制台程序路径，在仓库根目录执行以下命令。

```powershell
$worker = (Resolve-Path -LiteralPath .artifacts/story-demo/GameCueStory).Path
& $godot --path .artifacts/story-demo/ThirdChime -- "--story=$worker"
```

作者 LSM，Godot 发布者 Ehu Dynamics。采用 [Apache-2.0](../LICENSE) 许可。AI 参与了测试流程设计与优化、合成对话、绘图、文档和部分代码。
