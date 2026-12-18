# 在空白游戏里跑一次实时请求

[English](START.md) · [用自己的台词做批量验收](README.zh-CN.md)

物料台只在内存里给物品贴签。运行场景不需要 Python、服务器或额外输入包。请先用**空白工程**，实验包自带核心运行库。与已有 GameCue 版本同时导入可能出现重名程序集、脚本或模型资源。

## Godot 4.8

1. 把 `Godot/` 下的两个文件夹复制到 `project.godot` 同级。确认能看到 `res://addons/gamecue_ai/`、`res://addons/gamecue_reader/` 和 `res://samples/`。
2. 打开 [gamecue_desk.tscn](Godot/samples/gamecue_desk.tscn)。需要中文时，先在根节点勾选 **Chinese UI**。按 **F6** 运行当前场景。
3. 导出游戏时，在导出过滤器里包含非资源文件 `addons/gamecue_reader/speech.bin`。接入自己的游戏时保留两个插件目录，可以去掉 `samples/` 下的场景和两份脚本。

## Unity 2022.3

1. 把整个 `CSharp` 文件夹复制到 `Assets/` 下。确认 `Assets/CSharp/Resources/GameCueLab.bytes` 存在，保留运行库的程序集定义。
2. 创建空 GameObject，添加 **GameCue → Stock Desk** 组件（[GameCueDesk.cs](CSharp/Samples/GameCueDesk.cs)），点击 **Play**。示例占用整个 Game 视图，无需搭建 Canvas 或 EventSystem。
3. Inspector 里的 **Model** 留空就会读取包内资源。需要中文时，先勾选 **Chinese UI**。缺字时把含中文字形的字体拖到 **Text Font**。仅使用运行库时可去掉 `CSharp/Samples/`。自定义程序集需要引用 `LSM.GameAI`。

## 一分钟验收

| 操作 | 预期结果 |
| --- | --- |
| 输入“给线轴架贴签。”，点击**预览** | 显示 `CLARIFY`。桌上只有线轴和灯笼，两件都不贴签。 |
| **显示线轴架**，重新预览 | 显示 `PREVIEW`，目标为线轴架。 |
| 点击**确认目标** | 显示 `RESERVED`，只预留物品。点击**停止**或按 Esc，立即释放预留。 |
| 再次预览、确认，点击**撤回权限** | 待处理请求消失。恢复权限后仍须重新预览。 |
| 恢复权限，重新预览、确认，点击**贴签** | 显示 `VERIFIED`，只有线轴架已贴签，贴签按钮再次禁用。 |
| 依次预览“取消。”和“明天早餐吃啥？” | 分别显示 `CANCEL` 和 `NONE`，两次都不能确认。 |

**更换整批物品**会换上未贴签的新物件。修改输入、窗口失焦或等待 30 秒也会清除待处理请求。示例单独设置了贴签按钮，方便在确认后、写入前改变桌面。语言识别可能漏掉撤回意图，游戏必须保留独立的停止按钮。

## 换成自己的游戏

参考 [LabelDesk.cs](CSharp/Samples/LabelDesk.cs) 或 [label_desk.gd](Godot/samples/label_desk.gd) 配置模型、词表和宿主回调。界面与游戏逻辑分开。每个世界共用一本交互账本，每个角色有独立的读取器。游戏主线程持有宿主对象和接入脚本，读取器只交给这一份脚本使用。

| 宿主职责 | C# | GDScript |
| --- | --- | --- |
| 传入读取器和三个回调 | `new CommandPort(reader, Observe, Check, ApplyAndVerify)` | `Port.new(reader, observe, check, apply_and_verify)` |
| 展示返回的结果 | `var view = port.Ask(text, tick);` | `var view := port.ask(text, tick)` |
| 玩家确认后，预留所展示的目标 | `port.Confirm(view, tick)` | `port.confirm(view, tick)` |
| 再次检查，尝试结算一次 | `port.Settle(view, tick)` | `port.settle(view, tick)` |
| 手动接管、停用、卸载或变更场景 | `port.Stop()` | `port.stop()` |

C# 引入 `LSM.GameAI.Cooperation`。GDScript 声明 `const Port := preload("res://addons/gamecue_reader/command_port.gd")`。只有在游戏刚明确询问过某个动词时，才把这个动词 ID 作为 Ask 的第三个参数。输入要整句传递。超过 256 个 UTF-16 代码单元的请求会被拒绝，输入框自行截断可能丢掉句尾的撤回意图。

- **Observe** 在每一步重新构造 `TurnContext`，或包含 `actor`、`revision` 和 `items` 的字典。只传角色当下能看到且有权操作的物件和动作。权限撤回后即使马上恢复，也要提高 revision。物品替换时提高 generation。公开词表中不要写隐藏信息。观察值变化，包括位置测量值变化，都可能需要重新预览。
- **Check** 同步核对当前角色、动词、目标 ID、物件代次及实时权限。只有允许时才返回 `""`，拒绝时返回 `denied` 等简短原因 ID。检查期间不得修改世界。
- **ApplyAndVerify** 在写入处复核权限，同步修改并验证结果。只有成功才返回 true。若返回 false、抛出异常，或在写入期间收到停止请求，实际变化可能无法确定。先核对游戏状态，禁止自动重试。接入脚本无法撤销已经发生的写入，也不保证进程重启后只执行一次。
- **按下按钮时记住当时展示的对象**，第二个按钮同样处理。保留原引用。复制 Godot 字典或在松开时临时查找最新请求都会破坏这种绑定。`Pending` / `pending()` 和 `Running` / `is_running()` 反映当前资格。展示对象本身是固定快照。任何新输入都会撤销旧预览和旧预留。
- **角色共用单调递增的时钟**。示例以毫秒为单位，有效期 30,000 毫秒，包含执行时间。空闲时也要用同一时钟推进共享账本，或像示例那样在到期时主动停止。更换世界前停止所有请求，读档时把账本重置到更高的 epoch。不要从存档恢复旧按钮凭据。
- 回调应短小同步，不可挂起、等待或重入其他角色的命令流。跨进程和异步任务须另行安排权限、取消及结果核验。本地账本只能协调同一进程内的角色。

## 两个地点共用一个昵称

“柳湾”可能指花园，也可能指码头。即使码头已经离开视野，玩家也未必想去花园。给公开词表加一个可选参数，把“柳湾”标记成需要补全的昵称。第一个列表必须同时包含简称和全名。观察帧须给出当前可见目标的全名。

```csharp
var terms = new[] { "柳湾", "柳湾花园", "柳湾码头" };
reader.SetGlossary(new SpeechGlossary(terms, new[] { "柳湾" }));
```

```gdscript
var book := Reader.Glossary.new()
if not book.load_nouns(["柳湾", "柳湾花园", "柳湾码头"], ["柳湾"]):
    return
reader.set_glossary(book)
```

缺省情况下，只剩一个可见目标时，简称可能匹配它。名单只存公开文字，不保存目标归属、位置或权限。先停止待处理的请求，再在回合间更换词表。完全关闭词表时，读取器只能根据当下能看到的名称猜测有没有漏掉限定词。

## 复跑检查

在解压目录用 Python 3.11 或更高版本运行。每个参数都接可执行文件的完整路径，保留本机已安装的一项或多项即可。

```powershell
python -I -B -S entry/check.py --engine $engine --editor $editor --dotnet $dotnet
```

Godot 检查会无头启动场景并测试中英文界面逻辑。Windows 版 Unity 检查用引擎自带的程序集编译组件，再用 Mono 跑桌面逻辑，全程不开编辑器。.NET 10 选项检查可移植 C# 代码。测试覆盖旧按钮、角色争抢、停止、撤权、过期及写入失败。最终画面和导出包仍须在目标平台验收。
