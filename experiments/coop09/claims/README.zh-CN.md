# 两个 NPC 同时给一张素描编目 · 0.9 实验

[English](README.md) · [C# 档案台示例](../testbeds/ArchiveDesk.cs) · [GDScript 档案台示例](../testbeds/archive_desk.gd)

Lei 先看到了蓝色素描，告诉 Ami 可以往西边找。素描还被遮挡时，Ami 只听见声音，即使收到“编目蓝色素描。”这条指令，也选不出目标。等 Ami 有机会亲眼看清，两人就都能选中这张纸。玩家分别确认了两个预览，究竟谁来编目？如果玩家中途喊停，档案还会被改动吗？

这个教学场景刻意只用两个 NPC、一张共享的纸和一个动作。写入操作只是给计数器加一。顺着 C# 的 `Gather`、`Exercise` 或 Godot 的 `gather`、`exercise` 阅读，就能找到游戏需要提供视野、取得玩家确认和检查场景状态的位置。

## 接入游戏循环

每次载入世界，在宿主的模拟线程上创建一个 `ClaimRoom` 实例（[C#](ClaimRoom.cs)、[GDScript](claim_room.gd)）。每个 NPC 各自保留观察记录和操作预览。房间内部用 [C# 仲裁板](ClaimBoard.cs) 或 [Godot 仲裁板](claim_board.gd) 分配独占使用权，代码里称为租约。时钟、优先级和权限由游戏决定。仲裁板和租约都不要交给模型或写入存档。

| 正常回放中的时刻 | 宿主操作 |
| --- | --- |
| 第 0 刻 | 用 `Register` 为每个 NPC 指定唯一的席位、名字和允许的动作。调用 `Publish("sheet.blue", 1, true, 0)` 开放第 1 版素描。所有角色和动作都要用同一个资源 ID 指代这张纸。 |
| 第 0–1 刻 | 把各自的感知证据和允许观察的物品传给 `Senses(actor).Sample`。同伴提供的方位可以用来安排下一次观察，但不能代替目击、操作预览或玩家确认。 |
| 第 2 刻 | 用该 NPC 的当前视野调用 `Commands(actor).Ask`，向玩家展示预览。玩家明确同意后，才把这份预览和与之相符的当前视野交给 `Offer`。测试用代码模拟玩家同意。 |
| 第 2 刻 | 收齐申请后调用一次 `Resolve(2)`，返回值是新发放的租约数。重复调用返回 `-1`。如果先推进到第 3 刻，尚未裁决的申请就会被丢弃。 |
| 第 3 刻 | 重新观察，用原预览、最新视野和宿主检查函数调用 `Confirm`。只有拿到租约且检查通过的 NPC 才能开始。落选者需要重新预览并取得确认。 |
| 第 4 刻 | 再观察一次，调用 `Settle`，传入原预览、检查函数和同步写入并核实结果的回调。检查函数要重新核对权限和游戏里的目标，返回 `""` 放行，返回 `"denied"` 等原因码阻止操作。 |

`Offer` 成功只表示申请已入队。每件空闲资源由仍符合条件且优先级最高的申请者获得，优先级取 0–3。同级时从这件资源上次获选者的下一席开始轮转，提交先后不影响结果。更高优先级也抢不走仍有效的租约。同一轮中，不同资源可以分给不同 NPC。

新房间里，两人优先级都是 1 时，1 号席的 Lei 先获选。当 `expected == 2` 时，[Godot 示例](../testbeds/archive_desk.gd) 把 2 号席 Ami 的优先级设为 2，Ami 就能先于 Lei 获选。示例还故意让每个席位 `i` 重复提交同一份预览，试图提高优先级并延长租期。第二次调用必须失败。

```gdscript
require(room.offer(i, displays[i], views[i], 2 if expected == 2 and i == 2 else 1, 5), "consent")
require(not room.offer(i, displays[i], views[i], 3, 100), "duplicate refreshed lease")
```

用单调不回退的宿主时钟驱动 `Advance(tick)`，空闲时也要推进。第 2 刻提交、有效期为 5 刻的租约，**到第 7 刻就已失效**。如果预览更早到期，租约也会提前结束。重复提交或重新发布同一开放版本都无法续期。

## 中断、重复操作与回执丢失

- **玩家喊停就立即撤销。** 收到新输入、玩家接管或权限被收回时，直接调用 `Interrupt(actor)`。若还有观察任务排队，还需像 [Manifest.cs](../crowd/Manifest.cs) 那样单独停止它。新的 `Ask` 会取代之前的申请。即使玩家在结算检查函数内喊停，也来得及阻止写入。
- **核对整个可见范围。** 场景修订号、距离、遮挡情况发生变化，甚至旁边另一件可见物品被替换，都可能让排队中、已取得租约或已开始的操作失效。仅调整相同物品的枚举顺序没有影响。内容相同时也要传最新一帧。被 `Sample` 判为迟到或不属于该角色的数据包不会替换当前帧。
- **换人和读档时清理旧状态。** 复用席位前先调用 `Unregister`，即使新旧角色同名也一样。卸载或读档前调用 `Dispose`，之后新建房间。读档用例恢复了线索已经存在的时长，旧预览和租约在新房间中都无法使用。

关键顺序见 [ClaimRoom.Step](ClaimRoom.cs)。房间先消耗租约、关闭这个版本，**随后才调用写入函数**。

```csharp
bool Apply(Interaction command) => Active() &&
    board.Spend(r.Award, actor, r.Serial, r.Slot, r.Generation, tick) && effect(command);
```

| 回放用例 | 进入写入回调的次数 | 已核实成功的次数 | 宿主能确定的结果 |
| --- | ---: | ---: | --- |
| `stop_in_guard` | 0 | 0 | 在消耗租约前停止。只要素描仍然开放，玩家重新确认后即可再次申请。 |
| `duplicate` | 1 | 1 | 重复确认、重复结算均未造成第二次写入。 |
| `lost_ack` | 1 | 0 | 计数器已经增加，回调随后返回假，模拟成功回执（ACK）丢失。 |

**仅凭 `Settle` 返回 `false`，无法判断是否已经写入。** 宿主要单独记录是否进入过写入回调。结果不明时，先核对游戏里的实际状态，再决定是否发布更新的版本。已经消耗的版本即使获得新的确认也不能重试。房间只在内存里防止重复使用。需要跨崩溃或读档防重时，游戏还得自行持久化并核对变更。

## 从仓库根目录复现

准备 Python 3.9+ 和 .NET 10 SDK。以下命令运行 C# 检查。

```sh
python -I -B -S experiments/coop09/replay.py
python -I -B -S experiments/coop09/claims/checks/run.py
python -I -B -S experiments/coop09/claims/edge/run.py --dotnet-only
python -I -B -S experiments/coop09/crowd/check.py
```

在 Windows 上做跨运行时比对时，将 `$engine` 设为 Godot 4.8 控制台版可执行文件的路径，`$editor` 设为 Unity 2022.3 的 `Unity.exe` 路径。脚本借用 Unity 随附的编译器和 Mono 运行时，未启动 Play Mode，也未测试 IL2CPP。`--out` 要求指定尚不存在的目录。

```powershell
$trace = Join-Path .artifacts ("archive-" + [guid]::NewGuid().ToString("N"))
python -I -B -S experiments/coop09/replay.py --engine $engine --editor $editor --out $trace
python -I -B -S experiments/coop09/claims/checks/run.py --engine $engine
python -I -B -S experiments/coop09/claims/edge/run.py --engine $engine
python -I -B -S experiments/coop09/crowd/check.py --editor $editor
Import-Csv (Join-Path $trace "dotnet.csv") |
    Where-Object { $_.case -in "stop_in_guard","duplicate","lost_ack" -and $_.reverse -eq "0" -and $_.favored -eq "1" -and $_.zh -eq "0" } |
    Format-Table case,granted,began,effects,verified
```

## 如何解读数据

[档案台回放](../replay.py) 在 .NET、无界面 Godot 和 Unity 随附的 Mono 上生成了相同的规范化 CSV。192 种组合覆盖 24 个用例、两种申请顺序、两种优先级设置和两种语言。每个运行时都观察了 1,520 次，发出 184 份租约，开始 160 次，进入写入回调 32 次。其中 24 次核实成功，8 次故意丢失回执。大多数用例专门验证拒绝或取消，不能用 24 除以 192 估算准确率。

[仲裁板检查](checks/run.py) 生成 27,465 步操作，包含四个申请者的全部 24 种到达顺序，最多模拟 256 名申请者。[房间边界检查](edge/run.py) 中，.NET 和 Godot 在 74 个用例、1,328 步操作上的结果一致，涵盖检查期间喊停、递归结算、换人和读档。具体回调见 [Probe.cs](edge/Probe.cs) 和 [probe.gd](edge/probe.gd)。

[货单模拟](../crowd/README.md) 把[正序和逆序运行结果](../crowd/Manifest.cs)分别与 [Python 独立推算结果](../crowd/check.py)核对，.NET 与 Unity 随附的 Mono 结果一致。下表按**每个运行时、每种顺序单独统计**。

| 检查项 | 结果 |
| --- | --- |
| 观察范围 | 256 个模拟观察位每次只能看见 2–8 条记录，合计核对了 65,536 条发生变化的记录。 |
| 观察队列 | 调度观察 17,984 次，取消 64 次（主动停止 32 次、换人 32 次），过期 128 次。确认和结算时的额外观察另计。 |
| 换人与迟到输入 | 全程换人 48 次，拒绝迟到的数据包 1,280 个。 |
| [资源争用](../crowd/Races.cs) | 发出 130 份租约，在内存中标记 34 次，17 次收到回执，17 次故意丢失回执。 |
| 重复使用 | 重新开放已消耗版本的 34 次尝试全部被拒绝。过期写入和重复写入均为零。 |

以上测试按预设顺序在单线程中执行，使用合成的观察数据。结果只说明这些用例中的决策和状态变化，无法据此推断帧耗时、通用语言理解准确率、真实环境感知或物理设备控制能力。
