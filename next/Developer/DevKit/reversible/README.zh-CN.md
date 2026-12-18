# 撤销游戏已核实的修改

[English](README.md) · [C# 调音台](Mixer.cs) · [Godot 调音台](mixer.gd)

每个角色最多保留一次撤销机会，只适用于游戏明确允许还原的整数设置。示例中，玩家说“静音音乐”或“mute music”，游戏核实静音成功后，玩家可另按“查看撤销”，看到 **音乐音量 · 0 → 65**。只有再按“确认恢复”，游戏才会尝试写回。

仅接入能完整核对、还原、读回的设置。购买、发送消息、消耗道具、推进剧情、写存档等不可逆操作应排除在外。

## 用文字打开恢复预览

`UndoPort.RequestsReview(line)` 和 `Undo.requests_review(line)` 只判断完整短语。可以试“撤销”“撤回上一步”“撤销刚才的调整”。只有最近一次修改已经核实成功、允许还原、仍在有效期内且尚未展示恢复预览时才检查短语。命中后调用 `Review` 或 `review` 重新核对当前状态，展示差值。把这个新对象绑定到独立的确认按钮。任何文字都没有写入权限。

开始编辑时先撤掉旧按钮与未提交的请求。输入其他话、再次编辑已展示的恢复预览、切场景、失去控制或超时都要使这次机会失效。打开预览不会延长有效期。模块不联网、不写存档，也没有后台任务。

## 接入示例

复用已加载的 `SpeechHead` 和当前世界共用的交互账本。Godot 新建账本时先调用 `reset(1)`。每个角色创建一个调音台实例。端口由游戏保管，界面保留查看时返回的原对象。不要复制、序列化或把它交给模型。

```csharp
// using LSM.GameAI.Cooperation;
var mixer = new GameCueSamples.Mixer(model, world, "dj");
CommandPort.View OnText(string line, long tick) => mixer.Ask(line, tick);
bool OnConfirmCommand(CommandPort.View view, long tick) => mixer.Confirm(view, tick);
bool OnSettleCommand(CommandPort.View view, long tick) => mixer.Settle(view, tick);

// 显示 After → Before。把原对象绑定到单独的恢复按钮。
UndoPort.Change OnReviewUndo(long tick) => mixer.Undo.Review(tick);
bool OnConfirmUndo(UndoPort.Change shown, long tick) => mixer.Undo.Confirm(shown, tick);
```

```gdscript
extends Node
const Mixer := preload("res://mixer.gd") # 先把 mixer.gd 放到 project.godot 旁边。
var mixer: Mixer

func bind_game(model, world) -> void:
    mixer = Mixer.new(model, world, "dj")

func on_text(line: String, tick: int) -> Dictionary:
    return mixer.ask(line, tick)

func on_confirm_command(view: Dictionary, tick: int) -> bool:
    return mixer.confirm(view, tick)

func on_settle_command(view: Dictionary, tick: int) -> bool:
    return mixer.settle(view, tick)

# 显示 after → before。把原字典绑定到单独的恢复按钮。
func on_review_undo(tick: int) -> Dictionary:
    return mixer.undo.review(tick)

func on_confirm_undo(shown: Dictionary, tick: int) -> bool:
    return mixer.undo.confirm(shown, tick)
```

上面的步骤应分别放进对应的界面事件。传入同一单调时钟的当前刻数。若返回空对象或空字典，界面应隐藏恢复按钮。

## 换成自己的设置

1. 用同一个世界、角色和真实的 `DialoguePort.Settle` 或 `CommandPort.Settle` 方法创建 `UndoPort`。通过 `UndoPort.Settle` 调用原结算入口，返回值仍表示原操作是否成功。刚开始输入就清掉旧机会，即使后来只收到“取消”或“撤销”，也不会自动写回。其他角色取消自己的预约不会清掉本角色的机会。
2. 在游戏实际写入的回调里，明确列出允许撤销的动作和目标。先记旧值，写入一次，递增版本并读回核对。确认成功后才调用一次 `Record(world, action, before, after, revision)`。只有原命令结算成功且账本核实成功，这条记录才生效。未登记、重复登记或登记失败均不提供撤销。
3. 查看和确认时都要重查操控权、权限、存档代次、目标 ID、对象代次、字段版本和当前值。替换对象必须换代。所有写入方都要递增版本，包括“0 → 30 → 0”，这样才不会覆盖中途的修改。版本号不可回绕。
4. 按下确认时才短暂占用原目标。同步恢复回调里再次逐项比对，在写入前立即调用一次 `canWrite()`，通过后写回旧值、递增版本、读回核实。核对和写入之间不可挂起、发信号或调用无关回调。若确认回执丢失，实际写入可能已经发生。此时应重新读取游戏状态，禁止自动重试。
5. 开始输入、手动接管、禁用、退出角色或卸载时，调用 `Invalidate()` 并停止原命令流。更换世界或角色时重建端口。读档时用更高代次重置账本。示例保留 30 刻，第 3 刻完成的修改到第 33 刻即失效。重复查看不会延期。窗口可设为 1 至 36,000 刻。Godot 对应方法使用小写下划线命名。

## 本地验证

在套件根目录执行 `python reversible/check.py --help`。按本机情况提供一种或多种可执行文件路径，例如 `python reversible/check.py --engine "$GODOT_CONSOLE" --editor "$UNITY_EDITOR" --dotnet "$DOTNET_EXE"`。检查使用隔离临时项目，Unity 只调用自带的 Roslyn 和 Mono，不启动编辑器。

[实测记录](evidence.json) 覆盖 Godot 4.8、Unity 2022.3.62f2c1 自带的 C# 8 编译器与 .NET Standard 2.1 引用，以及 .NET 10。各端用真实识别器和内存调音台核对原操作结果、撤销可用性、恢复结果、最终音量、版本与恢复调用次数。测试范围不含声卡驱动和图形客户端。
