# 让本机已有的模型给角色挑动作

[English](README.md) · [角色请求](../story/README.zh-CN.md) · [随包工作器](../stage/README.zh-CN.md)

如果这台电脑上已有可信的 OpenAI 兼容推理服务，可以请它**从游戏预设的动作里选一个，或让角色保持静止**。角色状态、播放权限、动画、中断和存档仍由游戏控制。

Windows 试玩包实际使用 [stage](../stage/README.zh-CN.md) 里的 Qwen2.5-0.5B-Instruct。本扩展默认关闭，不改变试玩包。下面的验收使用临时程序构造协议响应，未加载或评估更大的模型。

## 已接入 StoryWorker 的项目只需换一行

DevKit 里每个引擎各有两个 LocalStory 文件，放在 StoryWorker、StoryAdvisor 同一目录即可。已接入的[每周记忆摘要](../recollection/README.zh-CN.md)可以保留。无需安装依赖、服务或提供 API 密钥。

创建一个**尚未启动**的工作器，把启动语句换成 C# 的 `LocalStory.Start(worker, port, model)` 或 Godot 的 `Local.start(worker, port, model)`。Godot 的 `Local` 按下方示例预加载。端口和模型名来自游戏信任的本机配置。端口为 1 到 65535 的整数，模型名须与服务回传的标识完全一致。模型名以英文字母或数字开头，总长 1 到 96 个 ASCII 字符，还允许 `_ . / : + -`，拒绝网址语法、双斜杠和连续两个点。

启动成功表示后台回调已注册，此时不会探测端口。等工作器就绪后，首次提交通过固定指令和公开请求格式检查的数据才会连接。沿用原有的提交、轮询和播放回执即可。使用 GestureRecollection 时，在原请求仍有效时提交 `story.Prompt(ticket, now)` 或 `story.prompt(ticket, now)`。

## 跟着码头看守说一句话

下面两个示例任选一个复制。将场景、剧情和动作标记替换成游戏已定义的值，每句对白使用不同的 `beat`。这些方法由游戏主线程调用，时间统一使用单调递增的毫秒数。

1. 明确选择本机服务后，只调用一次 `Enable(port, model)`。角色开口时调用 `Ask(now, beat)`。若返回 false，当前没有发出请求，让对白继续。
2. 后续每帧调用 `Poll(now, beat, canShow)`。每次都重新判断是否仍在发言、能否播放。只把返回的 `nod` 和 `wave` 映射到预设动画，空字符串不触发任何动作。
3. 取得非空结果后，在 2 秒内调用一次 `Receipt(now, visible)`。确认动作已出现在画面中才传 true，未能播放传 false。
4. 暂停、打断、台词结束或切换场景、角色、存档时，停止相应动画并调用 `Cancel()`。换世界、存档或角色后重建实例。退出时 C# 调用 `Dispose()`，Godot 调用 `close()`。

### C# 8 · .NET Standard 2.1 / Unity

```csharp
using LSM.GameAI;

public sealed class LocalCue : System.IDisposable
{
    readonly StoryWorker worker = new StoryWorker();
    readonly StoryAdvisor actor = new StoryAdvisor("pier", "slot1", "keeper",
        new[] { "nod", "wave" });
    StoryAdvisor.Ticket ticket;
    int job;

    public bool Enable(int port, string model) => LocalStory.Start(worker, port, model);

    public bool Ask(long now, string beat)
    {
        if (!worker.Ready || ticket != null || !actor.Update(now, "dock", "lost", beat, "warm"))
            return false;
        ticket = actor.Request(now, 6000);
        if (ticket == null) return false;
        job = worker.Submit(StoryAdvisor.Instructions, ticket.Prompt, ticket.Choices.Length, 5500);
        if (job == 0) Cancel();
        return job > 0;
    }

    public string Poll(long now, string beat, bool canShow)
    {
        if (job == 0) return "";
        if (!canShow || !actor.Update(now, "dock", "lost", beat, "warm") || !actor.Pending(ticket, now))
        { Cancel(); return ""; }
        var reply = worker.Poll();
        if (reply == null) return "";
        if (reply.Job != job || reply.Error.Length != 0) { Cancel(); return ""; }
        job = 0;
        var marker = actor.Resolve(ticket, now, reply.Wire, canShow);
        if (marker.Length == 0) ticket = null;
        return marker;
    }

    public void Receipt(long now, bool visible)
    {
        if (job != 0 || ticket == null) return;
        actor.Report(ticket, now, visible);
        ticket = null;
    }

    public void Cancel() { worker.Cancel(); actor.Interrupt(); ticket = null; job = 0; }
    public void Dispose() { Cancel(); worker.Close(); }
}
```

### Godot 4.8

```gdscript
extends RefCounted
const Local := preload("res://addons/gamecue_reader/local_story.gd")
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var worker := Worker.new()
var actor := Advisor.new("pier", "slot1", "keeper", ["nod", "wave"])
var ticket: Advisor.Ticket
var job := 0

func enable(port: int, model: String) -> bool:
    return Local.start(worker, port, model)

func ask(now: int, beat: String) -> bool:
    if not worker.ready or ticket != null or not actor.update(now, "dock", "lost", beat, "warm"):
        return false
    ticket = actor.request(now, 6000)
    if ticket == null:
        return false
    job = worker.submit(Advisor.INSTRUCTIONS, ticket.prompt, ticket.choices.size(), 5500)
    if job == 0:
        cancel()
    return job > 0

func poll(now: int, beat: String, can_show: bool) -> String:
    if job == 0:
        return ""
    if not can_show or not actor.update(now, "dock", "lost", beat, "warm") or not actor.pending(ticket, now):
        cancel()
        return ""
    var reply := worker.poll()
    if reply == null:
        return ""
    if reply.job != job or not reply.error.is_empty():
        cancel()
        return ""
    job = 0
    var marker := actor.resolve(ticket, now, reply.wire, can_show)
    if marker.is_empty():
        ticket = null
    return marker

func receipt(now: int, visible: bool) -> void:
    if job != 0 or ticket == null:
        return
    actor.report(ticket, now, visible)
    ticket = null

func cancel() -> void:
    worker.cancel()
    actor.interrupt()
    ticket = null
    job = 0

func close() -> void:
    cancel()
    worker.close()
```

## 服务要求与隐私

* 每次请求只向 `127.0.0.1:<端口>/v1/chat/completions` 发送一次明文 HTTP/1.1 POST。客户端直接使用数字 IPv4，不读取凭据、不探测服务、不监听端口、不使用代理、不跳转、不做认证协商，也不给模型发送可调用的工具。本机进程的身份无法通过这个接口核实。请使用自己控制的服务，确认它也把请求留在本机。服务端如何记录日志、转发请求或在断开后继续计算由服务端决定。
* 发出的内容只有模型标识、固定生成参数和两条消息。系统消息固定为 `StoryAdvisor.Instructions`，用户消息是顾问生成的 v1 JSON，包括公开的剧情标记、候选动作、特征、近期事件、习惯统计和可选的每周权重。请用编剧或程序预设的标记。不要把对白、玩家姓名、密钥或存档 ID 填进标记，格式检查无法判断字符串含义。
* 生成参数为 `stream=false`、`n=1`、`temperature=0`、`max_tokens=24`。要求 HTTP 200、`Content-Type: application/json`（可注明 UTF-8）、唯一且准确的 `Content-Length`，响应结束后关闭连接。仅接受 ASCII 编码的 HTTP/1.0 或 1.1，响应头上限 4096 字节，正文上限 16384 字节。流式、分块、压缩、重复头、转义键、Unicode 转义及歧义回复都会被拒绝。
* 回包须原样返回请求的模型名，且只有一个 `index=0`、`finish_reason=stop` 的助手答案。`content` 为不超过 64 字符的字符串，内容是仅含一个 `choice` 的对象，可在 JSON 语法允许处留空白。整数取值范围是 0 到本次候选动作数。若模型名为 `studio/local-8b:q4`，可接受的最小回包如下。

```json
{"model":"studio/local-8b:q4","choices":[{"index":0,"finish_reason":"stop","message":{"role":"assistant","content":"{\"choice\":1}"}}]}
```

可选元数据包括 `id`、`object`（须为 `chat.completion`）、`created`、`service_tier`、`system_fingerprint`，以及存放数值的 `usage`、`timings` 对象。解析器拒绝这些元数据对象以外的未知字段、工具调用、推理文本、多份答案、重复键、拒答和非空的对数概率。服务若使用其他响应格式，角色保持静止。

连接、读取和解析共用同一份时间预算，同时受工作器截止时间和提供器 15 秒上限约束。网络读写在后台线程执行。取消后丢弃当前任务并关闭连接，下次提交前等待工作器重新就绪。不会自动重试或切换服务。经游戏允许的有效 0 可以记为主动静止。出错、歧义、超时或取消不会伪造成选择了 0。

## 重放协议验收

在 DevKit 根目录运行。使用 Python 3.11 或更新版本，把变量设为可执行文件路径和已存在的临时目录。按需保留 `--engine`（Godot 4.8 控制台）、`--editor`（Unity 2022.3 的 Unity.exe，仅使用随附的 Roslyn 和 Mono）及 `--dotnet`（.NET 10 SDK）中的一项或多项。`--out` 为可选的新报告路径。

```powershell
python -B .\local_story\check.py --kit . --engine $godot --editor $unityExe --dotnet $dotnet --scratch $scratch --out .\local-story-run.json
```

验收程序在 IPv4 回环地址临时独占两个系统分配的端口。一个按 `check.py` 中的样例应答，另一个监测错误的代理访问和跳转。整个检查不访问已有服务。[验收记录](evidence.json)包含请求哈希、客户端主动断开、过期请求、游戏否决、畸形回包和记忆变更等检查结果。三端验证覆盖协议行为，未测试真实大模型效果、Unity 播放器或 IL2CPP。
