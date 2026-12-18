# 角色该看向哪里

[English](README.md) · [返回接入指南](../README.zh-CN.md)

第 10 刻，甲看到东边闪了一下。第 12 刻，乙才听甲说起。第 14 刻，甲发现自己看错了。乙仍然可以朝东看一眼，直到游戏把更正传过去或线索过期。甲说的方向不能用来选取、移动或预约某件物品。

`Attention` 适合控制转头、侧耳、追问等可中断的表现。游戏决定能看见谁、哪些声音能听清、同伴之间能否通信。每个角色持有一个实例，世界重载时重新创建会话和实例。单线程使用同一单调模拟时钟。

## Godot 4.8

```gdscript
const Focus := preload("res://addons/gamecue_reader/coop/evidence/attention.gd")
const Journal := Focus.Journal

func example() -> void:
    var space := Journal.Session.new(12)
    var a := Focus.new(4, 1, 1, space)
    var b := Focus.new(4, 2, 1, space)
    var note := a.observe(10, 12, Journal.SIGHT, Journal.EAST, 2)
    # 游戏已经判定双方能互相传达这条线索。
    b.tell(a, note, 12)
    var suggestion := b.read(2, 12)
    if b.current(suggestion, 13):
        print(suggestion.response, suggestion.direction)
    var correction := a.retract(note, 14)
    b.notify_retraction(correction, 15)
    assert(not b.current(suggestion, 15))
```

## Unity 或 C#

```csharp
using LSM.GameAI.Cooperation;

var space = new ClueJournal.Session(12);
var a = new Attention(4, 1, 1, space);
var b = new Attention(4, 2, 1, space);
int note = a.Observe(10, 12, ClueJournal.Sight, ClueJournal.East, 2);
b.Tell(a, note, 12);
var suggestion = b.Read(2, 12);
if (b.Current(suggestion, 13))
    System.Console.WriteLine(suggestion.Response);
var correction = a.Retract(note, 14);
b.NotifyRetraction(correction, 15);
System.Diagnostics.Debug.Assert(!b.Current(suggestion, 15));
```

C# 8 中把 using 放在文件头，其余语句放在已有方法中。构造参数依次是世界编号、角色席位、场景版本和会话，同一场景的席位须唯一。类别范围 0–15，游戏可把某一类映射到角色自定义的反应。观察有效区间为左闭右开，上例第 22 刻过期。每个角色只保留最近 16 条线索。

| 结果 | 宿主应做什么 |
| --- | --- |
| `look` 或 `listen` | 在每次实际采用前调用 Current。仍有效时才选择角色的动画片段。 |
| `ask` | 相同时刻、同等来源的线索方向冲突。没有方向，Current 返回 false。可以追问或保持原动画。 |
| 空结果 | 没有可用证据。保留已有动画，或用游戏自己的规则处理。 |

按**观察时刻**优先，同刻依次偏好亲眼看见、亲耳听见、同伴转告。重复转述不会累积票数。只有亲眼所见可以转告，同一条线索不能由听者继续转发。收到同类新线索或撤回其中一条会使这一类原来的建议失效，即使新线索随后过期也不能重放旧建议。其他类别的建议只受各自的失效时间、撤回及容量淘汰影响。更正对象只在游戏进程内部传递，不能当成网络身份凭证。这个可选层不持久化短期建议。

## 双角色与争用测试

`tests/ArchiveDesk.cs` 和 `tests/archive_desk.gd` 展示如何让听到方位的角色先观察，再请求给一张素描编目。让两个角色分别取得确认后，用同一 ClaimRoom 仲裁。程序会改变提交顺序、优先级、语言和环境，测试遮挡、断开、撤回、同名新物品、读档和结果丢失。写入为内存计数，未连接物理设备。

在开发包根目录运行。只保留本机已有的宿主开关。Unity 测试使用编辑器随附的编译器和 Mono。

```powershell
python -I -B -S attention/check.py --engine $engine --editor $editor --dotnet (Get-Command dotnet).Source --out observer-results.json
```

测试把每个环境的回放记录逐行对比。控制信号和动画分开处理，收到停止输入时应立即交回宿主控制权。
