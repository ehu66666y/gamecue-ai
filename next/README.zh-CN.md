# GameCue AI 0.9.7 · 开发工具包

[English](README.md) · [AI 接入技能](Developer/skills/gamecue-field/SKILL.md) · [换模型技能](Developer/skills/gamecue-models/SKILL.md) · [验收记录](TESTING.zh-CN.md) · [稳定版 SDK](../README.zh-CN.md)

> “别碰港口铜钟，换成敲响另一口铜钟。”

角色只看得到两口钟时，即使港口铜钟更近，也应预览敲响礁石铜钟。如果有三口同名的钟，应当先问清楚。玩家随后说“不，整个任务取消”，刚才的提案就应撤下。只有游戏能提交世界状态的变更。

[0.9.7 正式版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7) · [安装包与接入](engines/README.zh-CN.md) · [回归与限制](release/README.zh-CN.md)。请用空工程或项目副本接入，避免与旧版同名程序集和脚本混装。

> 八个场景首次盲测答对 656/704。0.9.7 修复后在相同输入上答对 676/704，112 次撤销均已识别。[检查结果和原始记录](release/README.zh-CN.md)

[检查说话者、改口与误执行](intent/README.zh-CN.md) · [五份编码器的增量适配记录](Developer/checks/GATE.zh-CN.md) · [灯下拾遗的动作记忆](Developer/DevKit/acting/README.zh-CN.md)

[区分物主与部件](Developer/parts/README.zh-CN.md) · [接入可选的指代复核](advice/README.zh-CN.md) · [复核 Skill](../skills/gamecue-review/SKILL.md)

[馆员何时抬手](gesture/README.zh-CN.md) · [设置动作候选与预算](Developer/tendency/README.zh-CN.md)

[安装插件或直接打开示例](engines/README.zh-CN.md) · [在本机重建安装包](export_engines.py) · [让角色从有限观测中发现异常](Developer/latent/README.zh-CN.md) · [优先复核可能误判的动作](Developer/review/README.zh-CN.md)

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

## 在 Godot 里试一次改口

用 Godot 4.8 导入构建目录里的 `DevKit/Godot/project.godot`，按 **F5** 打开失物铺，再按 **F2** 进入调音台。先说「把钢琴调高」，改成「把它调低」，再说「换成鼓组」。确认前只有鼓组待调低，钢琴应保持原样。按 **Esc** 清空预览，再试试确认后撤销。

| [深夜调音台](Developer/DevKit/mixing/README.zh-CN.md) | [灯下拾遗](Developer/DevKit/stage/README.zh-CN.md) |
| --- | --- |
| [![钢琴音量仍为 40，右侧预览调低至 20](studio17/with-worker/studio-mixing.png)](studio17/with-worker/studio-mixing.png) | [![离线剧情模型选中抬指动作，右侧保留最近已演出的动作](studio17/with-worker/studio-lantern.png)](studio17/with-worker/studio-lantern.png) |
| 预览不改变设备音量。[查看撤销界面](studio17/with-worker/studio-undo.png) | 在关键台词前选择小动作或跳过。[查看未装剧情模型时的界面](studio17/no-worker/studio-lantern.png) |

两张图均取自 Windows 试玩包实测。源码构建默认不含外部剧情模型。下方有可选接入步骤。

## 把首次读取放在场景加载时

读取模型文件后、放行玩家输入前，用同一个 `model` 做一次预热。C# 调用 [`ReaderWarmup.Run(model)`](Developer/DevKit/CSharp/Runtime/ReaderWarmup.cs)。Godot 调用 [`preload("res://addons/gamecue_reader/reader_warmup.gd").run(model)`](Developer/DevKit/Godot/addons/gamecue_reader/reader_warmup.gd)，返回 `false` 时保持输入关闭。预热使用临时场景和独立的执行记录。

加载画面需要持续响应时，改用 [Unity 后台加载](Developer/startup/README.zh-CN.md)或 [Godot 分帧预热](Developer/prelude/README.md)，三种方法选其一。分别记录加载、第一次输入和后续输入。参考[同一批 32 条输入的实测](TESTING.zh-CN.md)，再按自己的目标设备设定预算。

## 用自己的关卡检查误操作

把[示例清单](Developer/field/collection.json)里的 `worlds` 换成你的角色此刻看得见的物体、可用动作和别名，存到仓库根目录的 `room.json`。也可以只导出 `worlds`，无需编写题目。第一次建议加上 `--require-coverage`，检查关卡是否足以构造对照。

```sh
python -X utf8 -I -B -S .artifacts/edge10/role_check.py --scene room.json --out .artifacts/room-report.json --require-coverage
```

举例来说，当指定的云母不能旋转，旁边的萤石却能旋转，角色应当停下或询问玩家，不能擅自换目标。工具会交换物体顺序、模拟移除目标，并检查撤销和过期授权。先看报告中跳过的类型，再补充[玩家自己的说法](Developer/ROLES.zh-CN.md)。自动生成的对照能发现接线和权限错误，不能代替陌生玩家测试。

## 角色能知道什么

只传入角色能感知的内容。解析器从当前词表中找动作与物体，按**玩家说出的顺序**理解“前一个”和“后一个”。引文不能授予权限。物体身份、可用状态、版本与执行回执始终由游戏复核。取消待执行的请求，不能自动逆转已经发生的效果。

在具身仿真环境中，可以用同一套接口连接局部观察、动作提案与执行结果回传。在自己的场景中分别测试遮挡、超时、高负载和人工接管。真实设备还需要独立的安全联锁。

[灯塔示例](Developer/forecast/README.zh-CN.md)把外接模型对下一次观测的预测与实际观测做对比。例如，预期只有北灯闪亮，角色却在东方看到额外的一闪，系统可建议向东看。证据不足时只建议再观察。只有两次都可见的方向能参加比较。接口支持匹配的 JEPA 风格特征，示例用合成向量，未附带或实测 JEPA 权重。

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

在需要问清“它指的是谁”的界面里，可以用[独立复核示例](advice/README.zh-CN.md)标出一个选项。示例默认关闭，保留手动选择和确认。
