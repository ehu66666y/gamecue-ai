# 台词照常播放，后台判断要不要抬手

[English](README.md)

`StoryWorker` 在后台回答[当前角色的一次请求](../story/README.zh-CN.md)。角色什么时候说话、能否做动作、如何中断与播放姿势，都由游戏决定。不开启时，基础包无需模型或原生库。本地推理版适用于 Windows x64，把可信的 `GameCueStory` 文件夹放在游戏旁即可。玩家无需安装 Python，也无需启动模型服务。

## 启动与接入

建议在进入场景时预热一次。`start` 返回成功代表线程已启动。等 `ready` 为真再提交请求。Godot 4.8 导出包默认在游戏程序旁寻找目录，编辑器内运行时则在项目根目录查找。

```gdscript
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var worker := Worker.new()

func _ready() -> void:
    worker.start()

func submit_ticket(ticket) -> int:
    return worker.submit(Advisor.INSTRUCTIONS, ticket.prompt, ticket.choices.size(), 3500)

func _exit_tree() -> void:
    worker.close()
```

Unity 传入本机安装目录的绝对路径。Windows 独立播放器的 `Application.dataPath` 通常指向游戏的 `_Data` 目录。编辑器测试时可改为项目外的实际目录。

```csharp
using System.IO;
using LSM.GameAI;
using UnityEngine;

public sealed class StoryHost : MonoBehaviour
{
    public readonly StoryWorker Worker = new StoryWorker();

    void Awake()
    {
        string game = Path.GetDirectoryName(Application.dataPath);
        Worker.Start(Path.Combine(game, "GameCueStory"));
    }

    public int SubmitTicket(StoryAdvisor.Ticket ticket) =>
        Worker.Submit(StoryAdvisor.Instructions, ticket.Prompt, ticket.Choices.Length, 3500);

    void OnDestroy() => Worker.Close();
}
```

主线程同时保留后台实例、正整数任务号、角色和**请求对象原件**。任务号为 0 表示没有接收请求。随后逐帧调用 `worker.poll()` 或 `Worker.Poll()`。没有回复时返回 null。每条回复只能领取一次，包含 `job`、`wire`、`error`、`elapsed_ms`，C# 使用 PascalCase 各单词首字母大写的命名方式。

任务号匹配后检查 `Pending`。提前收到的答案由游戏暂存，等实际开始说话时再把原始回复和当前权限交给 `Resolve`。提交或推理失败时，用空字符串和 false 结束请求。只有确认动画实际播放后才调用 `Report` 记录成功。

台词改变或被打断时调用 `Cancel`，丢弃暂存结果并让角色撤销请求。`Busy` 立即清除，`Ready` 恢复后才能提交下一条。一个实例最多有一个任务，尚未领取的结果也占用这个名额。CPU 推理在检查到取消信号或超时后中止。后台会读完可能刚好发出的旧回复，等到取消确认再接收新任务。750 毫秒没等到确认就关闭该通道。退出时调用 `Close` 回收线程，先通知只读子进程停止，短暂等待后仍未退出就强制结束。子进程也守候父进程句柄，因此输入管道尚未关闭时也能随父进程退出。

## 模型实际决定了什么

Qwen 只接收固定指令与剧情标记组成的紧凑 JSON。任务号、选项数量和单调时钟预算属于传输层。禁止把原始台词、按键、账号信息或存档快照塞入提示词。合法回复限于 `{"choice":0}` 表示保持静止，或 1 到 8 范围内指向当前候选动作的单个数字。空回复、过长回复、过期回复或错误格式都不能授权动作。推理失败与明确选择静止会分别记录。

实测 Qwen2.5-0.5B-Instruct Q4_K_M 直接补全 JSON 数字时倾向反复输出 0。这个 CPU 后台会在请求末尾追加同一句问题，询问角色是否需要用动作强调这句台词。它比较 `Yes` 与 `No` 两个候选词元的原始分数。只有前者严格更高才选择动作。如果有多个候选动作，再让模型从 JSON 前缀后面给各个序号打分，选出其中一个。最后只输出该序号组成的 JSON。后台没有按具体剧情标记匹配的规则。只复用共同的系统提示前缀，每次都从当前请求读取角色历史。

## 换用更大的模型

用 `StartProvider` 或 `start_provider` 传入游戏已有的本地推理函数或局域网客户端回调，无需启动 Windows 子进程。回调按顺序接收 `instructions、prompt、count、timeoutMs、shouldStop`，返回严格符合上述格式的字符串。地址和鉴权信息留在客户端配置中，勿写入提示词。默认子进程通过专用管道通信。本机已有兼容聊天服务时，还可显式启用[本机 HTTP 适配器](../local_story/README.zh-CN.md)。

```csharp
public static StoryWorker Connect(StoryWorker.Provider complete)
{
    var worker = new StoryWorker();
    if (!worker.StartProvider(complete)) throw new System.InvalidOperationException();
    return worker;
}
```

```gdscript
func connect_model(complete: Callable) -> bool:
    return worker.start_provider(complete)
```

回调在后台线程中执行。连接和读取都要设定超时时间，等待期间检查 `shouldStop()` 或 `should_stop.call()`。自定义进程内回调需要自行响应取消。Godot 退出时会等待线程结束，永久阻塞的回调也会阻塞退出。测试全程没有向局域网发送请求。

## 复测 Windows 原版工作进程

这项检查需要配套的 Windows x64 完整 Studio 试玩包。请保留其中原版 `GameCueStory` 目录的全部文件，包括 `Licenses`。便携源码构建提供[检查脚本](check.py)和[工作进程源码](worker.cpp)，不含可执行程序、模型、CPU 库和打包工具。

准备 Python 3.11 或更高版本和 .NET 10 SDK，在构建或解压后的 `DevKit` 目录运行。将 `$story` 设为可信的原版目录路径，`$godot` 设为 Godot 4.8 控制台程序路径。报告请用新文件名。

```powershell
python -X utf8 -I -B -S stage/check.py --folder $story --engine $godot --output ../story-check.json
```

加上 `--editor $unityExe`，指定 Unity 2022.3 的 `Unity.exe` 路径，即可同时测试编译器和 Mono。脚本核对原版发行清单、可执行程序、模型和 CPU 库。可用 `--expected-sha256` 额外核对可信记录中的程序摘要。正式发行时将该程序摘要作为 `Start` 的第二个参数传入。

换用[适配后的剧情模型](../../autostory/README.zh-CN.md)时，用已核验的候选清单重新生成示例副本。本检查脚本只接受原版发行包。

## 本机实测

[完整记录](results.json)包含每个环境的 17 条人工设计输入。其中 8 个新场景在提示词开发完成后测试，另有两组只改变历史的对照和一条双动作请求。[cases.tsv](tests/cases.tsv) 第 8 列记录设计时的基础动作偏好，只对 `held_` 开头的 8 条计算命中情况。三个环境的提示词摘要和回复逐条一致。8 个新场景中有 7 个符合偏好，洪水预警场景漏掉了强调动作。两组历史对照都在加入 25 秒前的一次已播放动作后从 1 变成 0。样例只验证模型是否会随上下文改变选择，无法据此推断通用准确率或动作审美水平。

| 环境 | 就绪 ms | 首次回复 ms | 后续中位数 ms | 提交与轮询峰值 µs | 取消到恢复 ms | 推理中关闭 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Godot 4.8 | 446 | 268 | 124 | 47 / 12 | 9.9 | 10.8 |
| .NET 10，C# 8 | 478 | 271 | 124.5 | 22 / 48 | 30.7 | 15.9 |
| Unity 2022.3 Mono，.NET Standard 2.1 | 467 | 269 | 122.5 | 24 / 63 | 31.0 | 47.0 |

上表是同一台 Windows 机器以四个 CPU 推理线程运行一次的记录。另测了空回复、错误格式、重复字段、队列拒绝、超时、取消、恢复、模型与动态库损坏、加载或推理期间退出，以及父进程消失。输入管道仍打开的情况下，后台在父进程退出后约 12.8 毫秒结束。尚未运行 Unity 独立播放器或 IL2CPP 构建。

在中文与 UTF-8 控制台之间切换时，Mono 有可能给第一个数据帧加上字节序标记。发送端固定使用无前导字节的 ASCII。回归会检查管道编码并实际取回首个结果。
