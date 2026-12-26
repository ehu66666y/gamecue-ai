# 一次输入有好几个版本时，听哪一句

[English](README.md) · [回到接入手册](../GUIDE.zh-CN.md) · [完整用例](streams.json) · [Godot 驱动](stream.gd.inc) · [C# 驱动](stream.cs.inc)

在调音台上试一次。默认只允许两次追问，演示前先在 Godot 调用 `port.configure_edits(6)`，或在 C# 调用 `port.ConfigureEdits(6)`。预览“播放雨声”，再说“把风声设成循环”，接着说“把雨声静音”。此刻按**上一个**，应当重新显示“循环风声”。按**最初的选择**，重新显示“播放雨声”。说“撤销”会关闭整个待办。到这里，游戏世界一次都没被写入。

`DialoguePort` 只保存当前角色、当前场景、当前时间窗内不同预览的动作与对象 ID。返回旧选项时先丢掉它之后的分支，再向当前世界申请全新的预览。选择记录中没有可复用的执行权。已经完成的操作由游戏自己的事务或存档系统处理。

## 接到自己的输入框

先按[空工程接入](../DevKit/START.zh-CN.md)加载读者和动作词表。给对象稳定 ID 和独立的世代号。即使物体暂时离场，也保留公开叫法表 `SpeechGlossary`，这样“拿蓝杯”才不会在蓝杯消失后误指向红杯。向模型传入角色可感知的内容，隐藏信息由宿主在许可检查中处理。

| 事件 | Godot | C# |
| --- | --- | --- |
| 建立一个角色的端口，按需允许 6 次追问 | `port.configure_edits(6)` | `port.ConfigureEdits(6)` |
| 游戏先问“循环哪段？” | `port.offer("loop", tick)` | `port.Offer("loop", tick)` |
| 键盘开始编辑或语音开始，立即撤回旧授权 | `draft = port.begin(tick)` | `draft = port.Begin(tick);` |
| 同一次输入的最终文本到达 | `view = port.submit(draft, text, tick)` | `view = port.Submit(draft, text, tick);` |
| 用户明确要求回到上一个选择 | `view = port.revisit_previous(tick)` | `view = port.RevisitPrevious(tick);` |
| 用户明确要求最初的选择 | `view = port.revisit_first(tick)` | `view = port.RevisitFirst(tick);` |
| 玩家看到动作与对象后确认 | `port.confirm(view, tick)` | `port.Confirm(view, tick)` |
| 真正生效前再检查并调用应用回调 | `port.settle(view, tick)` | `port.Settle(view, tick)` |
| 用户取消、离开或切换角色 | `port.stop()` | `port.Stop();` |

- `view` 必须是屏幕上仍在显示的同一份预览。判断 `route == "preview"`，其他分支清掉旧按钮。每次确认和结算都检查返回值。旧副本、重复回执、过期票据都不能执行。
- 编号用单调递增的游戏时钟。构造函数的 `window` 默认为 180 个 tick，范围 1 到 36,000。首次预览或游戏提问启动倒计时，追问不会续期。默认 2 次追问，允许 2 到 16 次。重设次数会撤销当前输入，即使参数越界也一样。
- 共享同一个世界的角色要共用时钟。每帧调用一次 `ledger.advance(tick)` 或 `ledger.Advance(tick)`。占用会在对话截止时间和本次票据寿命中较早的时刻释放。例如第 10 帧提问，窗口为 60 帧，第 65 帧改口，新票据最迟也在第 70 帧失效。其他角色此时可以重新申请。不要用旧时间补交草稿或提问。
- 回到上一个选择时，会重新核对当时的动作和对象 ID。两个同名物体仍然是两个实例。若权限检查或执行回调触发另一角色停止，停止请求会在回调结束时释放对应占用。回调中不要递归确认、结算或推进时钟。
- 输入期间若对象换代或场景改变，丢弃该输入。取消、切图、超时和结算都会结束旧的编辑序列。拿不到上一个明确的选择时，请玩家重新指定。手柄按键直接调方法，不必把按钮翻译成一句话。
- 观察回调须返回同一角色的完整当前视图。权限回调以空字符串表示允许。应用回调由宿主执行并核验实际结果。跨帧动作还要由引擎自行管理中断、碰撞、剧情边界与持久化。若确认后发生新输入，先停止准备动作再决定是否受理。

## 复验

从开发包根目录执行。仅运行第一条需要 Python 3.11+ 和 .NET 10 SDK。第二条增加 Godot 4.8 控制台和 Unity 2022.3 编辑器自带的 Mono。把变量设为本机可执行文件路径。

```powershell
python -I -B -S sessions/check.py
python -I -B -S sessions/check.py --engine $godot --editor $unity --out ../session-traces
```

每个场景的 `steps` 顺序为 `[输入, 事件, 期望路由, 期望动作, 期望目标]`。引擎只收到输入与事件。`reserve` 让旧确认在下句开始时失效，`late_draft` 让旧的转写晚到，`late_deny` 在确认后撤权，`replace_after` 在确认后替换对象。`commit` 会尝试确认和结算一次，再故意重试，核对真正写入的动作与对象。输出目录必须全新，记录不含原话，可能含项目内部 ID。
