# 给“离它最近的那一把”加个提示

[English](README.md) · [复核 Skill](../../skills/gamecue-review/SKILL.md) · [指代接口](../Developer/DevKit/reference/README.zh-CN.md) · [回到 1.0](../README.zh-CN.md)

雨棚下有两把伞，玩家说“递给我离它近的那一把”。如果“它”可能指长椅，也可能指树，先让游戏展示这两个参照物。玩家补充“以门边的椅子为准”，界面可以在“长椅”旁加一个提示。玩家点选后，由游戏重算哪把伞更近。两把仍一样近就再问一次。**提示不能代替选择、确认或执行。**

这个适配器独立于开发包，默认关闭。它只处理当前 `ReferencePort` 发出的 `which_reference` 或 `which_object`，接受 2～8 个选项。它不接管一般的命令、闲聊和取消，也不会自动改造示例里的 Stock Desk。

## 先试一次离线回归

在源码根目录使用 Python 3.11+ 与 .NET 10 SDK。已有同一版本的完整开发包可以跳过第一步。

```sh
python -I -B -S -X utf8 next/build.py --out .artifacts/edge10
python -I -B -S -X utf8 next/advice/check.py --kit .artifacts/edge10
python -I -B -S -X utf8 next/advice/records.py
```

第二条在临时副本里编译并调用模拟复核器，核对默认关闭、标签过滤、过期、抢先停止和明示确认。可附加 `--engine <Godot控制台程序>`、`--editor <Unity.exe>` 和 `--out <新报告路径>`。Unity 参数只使用随附编译器和 Mono。第三条核对已发布的程序摘要与两组历史结果。三条命令都不需要密钥或模型。

## 接到自己的菜单

1. 在构建出的 `DevKit` 的工作副本里，把 [ReferenceAdvice.cs](../Developer/advice/ReferenceAdvice.cs) 放到 `CSharp/Runtime` 的同一程序集，或把 [reference_advice.gd](../Developer/advice/reference_advice.gd) 放到 `Godot/addons/gamecue_reader`，保留两套 Godot 插件和词表。不要覆盖用来验签的开发包。
2. 主线程上为每个角色独立建立读取器。传入原有的观察、权限检查和执行回读函数。C# 用 `new ReferenceAdvice(reader, observe, check, applyAndVerify, enableAdvice: true)`，Godot 用 `Advice.new(reader, observe, check, apply_and_verify, true)`。沿用单调递增的游戏时钟。
3. 先调用 `Ask/ask`，把原始问题对象绑定到每个按钮。为每个选项手写可公开的显示名，向复核器仅提供获准发送的原意和这些名称。没有明确许可就略过复核。映射表、存档和隐藏物体保留在游戏里。两端的 Unicode 规范化不同，提前检查重名、同形字和嵌在句中的内部编号。过滤器不能自动脱敏。
4. 先展示全部选项。下面是回调片段，`votesFor`、`votes_for` 和高亮函数由游戏实现。每类证据按当前问题的选项顺序给分，分别校准分数下限和领先幅度。同一模型的不同量化文件算一类。默认需要两类独立证据。没有可用证据时让玩家选，也可以在取得许可后对同一请求直接用 `QueryAsync/query`。不要在同一次问题上反复尝试。

### C#

```csharp
// Inside a game-thread callback with the original clarification still visible.
var request = port.BeginReview(shown, tick, approvedLine, "en", labelForId, 1000);
if (request != null)
{
    pendingQuestion = shown;
    pendingRequest = request;
    pendingTask = port.DecideAsync(request, votesFor(request), tick, optionalClient);
}
```

```csharp
// On the game thread each tick. A completed task never selects an item.
port.Expire(tick);
if (shown != port.Pending) CloseOnlyThisMenu(shown);
if (pendingTask != null && pendingTask.IsCompleted)
{
    int row = pendingTask.Status == System.Threading.Tasks.TaskStatus.RanToCompletion
        ? port.Finish(pendingRequest, pendingTask.Result, tick) : -1;
    if (pendingQuestion == port.Pending) HighlightOnly(row);
    pendingTask = null;
}
```

### Godot 4.8

```gdscript
func show_hint(question: Dictionary, public_text: String, labels: Dictionary) -> void:
    var request := port.begin_review(question, tick, public_text, "en", labels, 1000)
    if request.is_empty():
        return
    var done := await port.decide(request, votes_for(request), tick, optional_client)
    var row := port.finish(request, done, tick)
    if is_same(question, port.pending()):
        highlight_only(row)
```

只要菜单还在，每帧都调用 `Expire/expire`，包括复核完成和未启动的情况。问题对象改变时才关闭对应的旧菜单，单纯超时仍允许手选。取消回调必须立即返回。Godot 的 `tick` 是场景成员，等待期间继续更新。用 `-1` 清空高亮。界面始终接受手动选择。原问题有效时调用 `Select/select`，若得到预览，等一次独立的确认才调用 `Confirm/confirm`。抵达且世界仍然有效时仅对同一预览调用一次 `Settle/settle`。改口、取消、权限变更、失去目标、切场景或接管输入时立即 `Stop/stop` 并清屏和清理待处理任务引用。读档后重建实例。完整用例见 [C#](Checks.cs) 和 [Godot](checks.gd)。

## 模型到底帮上了多少忙

[离线回执](records14/offline.json) · [本机 Qwen 回执](records14/local.json) · [复核服务配置](../../docs/REVIEW.md)

| Windows x64，本机 CPU | 明确要求 1 | 明确要求 2 | 线索不足 |
| --- | --- | --- | --- |
| .NET 10 | 提示正确，475 ms | 要求澄清，471 ms | 要求澄清，474 ms |
| Godot 4.8 | 提示正确，551 ms | 提示正确，544 ms | 要求澄清，523 ms |
| Unity 2022.3 Mono | 提示正确，658 ms | 要求澄清，639 ms | 要求澄清，584 ms |

每端另外三条问句均由服务提前拒答，一条请求在处理途中撤销。问句不要改写成命令来绕过拒答。模型不能写入游戏状态。两份 C# 测试使用相同输入，Godot 的物体和句子不同。表中是每个请求一次的往返时间，不能排名引擎或估计模型准确率。复核没有参与 704 条首轮盲测。

在已核验依赖的 Windows x64 环境，给上述 `check.py` 加 `--local --native-dir <CPU运行库目录> --gguf <模型文件>` 可启用本机临时回环服务。测试限定 Qwen2.5-0.5B-Instruct Q4_K_M 并核对权重摘要。游戏可另选[本机、局域网或托管复核](../../docs/COORDINATION.md)。远程路径没有参加本次测试，凭据只放在受信任的服务端。

### 预览 14 改了什么

表中数据是在其他测试同时运行时测得的。保留了上一轮[离线测试](records13/offline.json)和[本机推理](records13/local.json)的原始数据。之前，复核结束、未开启复核或已超时后，如果现场已经变化，旧菜单可能继续显示。现在只要问题还在，接口就可以持续核对原问题。测试包括观察回调前和回调内世界时钟前进两种情况。只有模型超时时，玩家仍可手选。[运行时文件](../Developer/advice/README.zh-CN.md)已经随开发包构建。
