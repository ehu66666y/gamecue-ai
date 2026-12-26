# 只让模型判断这一个手势是否合适

[English](README.md) · [角色表演](../README.zh-CN.md) · [后台进程](../../DevKit/stage/README.zh-CN.md)

当游戏已经选好**一个可选的表演手势**，只想再判断这句话值不值得用动作强调时，可以启用 Accent。它使用随包提供的 Windows x64 CPU 程序。原生程序对单个候选本来就只比较 Yes 和 No。Accent 把输入缩成一段描述，把当前台词节拍和语气放在末尾。模型的选择可能随之改变，请用自己游戏里的台词节奏和情境验证。

## 启动时选择

每个后台实例只启动一次。传入可信安装目录的绝对路径和构建时确认的可执行文件 SHA-256。与 `Start` 相同，省略摘要时会读取本地校验文件。Godot 的目录留空时，编辑器会在项目根目录查找 `GameCueStory`，导出后则在游戏程序旁查找。

```csharp
// 预热时调用一次。场景存续期间保留这个实例。
var worker = new LSM.GameAI.StoryWorker();
bool launched = worker.StartAccent(directory, expectedSha256);

// 后续提交原始票据，使用游戏计算的剩余毫秒数。
int job = worker.Ready
    ? worker.Submit(LSM.GameAI.StoryAdvisor.Instructions, ticket.Prompt,
                    ticket.Choices.Length, remainingMs)
    : 0;
```

```gdscript
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var worker := Worker.new()

func warmup(directory: String, expected_sha256: String) -> bool:
	return worker.start_accent(directory, expected_sha256)

func submit_ticket(ticket: Advisor.Ticket, remaining_ms: int) -> int:
	if not worker.ready:
		return 0
	return worker.submit(Advisor.INSTRUCTIONS, ticket.prompt, ticket.choices.size(), remaining_ms)
```

启动返回成功表示后台线程已启动，加载完成后才会就绪。只提交仍有效且剩余时间为 1 到 30000 毫秒的票据。任务号为零表示未提交。成功后保留原票据，用 `PollJob(job)` / `poll_job(job)` 轮询，用 `CancelJob(job)` / `cancel_job(job)` 取消。离开场景时始终调用 `Close()` / `close()`，预热中离开也一样。如果现有表演控制器管理任务，把已启动的实例交给它，由控制器完成提交和轮询。

单独复制运行时代码时，应同时包含 `StoryAdvisor`、`StoryWorker` 和 `LocalStoryWire`。对应的 Godot 文件是 `story_advisor.gd`、`story_worker.gd` 和 `local_story_wire.gd`。

## 发给本地程序的内容

游戏仍提交原始指令和 JSON。只有一个候选时，后台线程先用原有 `LocalStoryWire` 校验指令、字段、数量、取值范围及重复键。校验或转换失败返回 `invalid`，不会把原文补发给程序。提交阶段也可能提前拒绝格式不合规的数据。转换时间计入原有截止时间。

描述保留角色特征、近期动作及距今秒数、候选动作的重复次数和可选的周权重，以及手势、场景、剧情、观察记录的标识、节拍和语气。同一类记录的先后顺序不变。下划线转为空格后会合并连续空白。其他动作的习惯、每条旧记录的场景细节和观察记录的时间会省去。没有额外历史时，发出的描述可以是

```text
Gesture: palm out. Scene: roof. wind rises. Speaking: look up. Tone: Quiet-2.0.
```

有 **2 到 8 个候选**时，原生程序可能在 Yes 之后继续排序，因此仍使用原始完整指令和内容。默认 `Start` / `start` 和 `StartProvider` / `start_provider` 保持原样，HTTP 提供方也一样。Accent 不新增远程请求、日志或跨请求记忆。

返回值只是一条表演建议。零表示不做动作，一表示唯一候选。过期、取消、场景变化、动作许可和最终姿势都由游戏判断。不要用这个结果授权执行命令、写入数据、购买或其他不可逆操作。

## 离线检查

在开发包根目录执行下方命令。`$godot` 指向 Godot 4.8 控制台程序，需要 Python 3.11 以上和已安装的 .NET 10 SDK。

```powershell
python -I -B -S .\performance\accent\check.py --scratch "$env:TEMP" --dotnet (Get-Command dotnet).Source --engine "$godot"
```

只测 C# 可省略 `--engine`。两端会对照同一份期望字节，并检查自定义提供方收到的原始内容。Windows 上的 `pipe=1` 表示还会从 [AccentChecks.cs](AccentChecks.cs) 临时编译本地测试程序，实际检查两种启动方式发出的数据、无效输入、超时、取消和恢复。其他平台显示 `pipe=0`。这些检查只验证传输行为，不加载模型，也不测模型判断效果。
