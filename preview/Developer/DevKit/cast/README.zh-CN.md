# 两位说话人共用一个故事模型

[English](README.md)

玲在解释银铃里藏着什么，梅在招呼客人进门。两句台词都可以直接开口。一个本地 CPU 工作进程依次参考各自的场景、剧情、语气、性格和近期习惯。每位角色各自运行 141 字节的手势小模型，控制食指抬起和落下的节奏。游戏可以随时否决这个动作。

## 在 Godot 4.8 里接两只手

1. 将开发包中的 `Godot/addons` 和 `Godot/samples/cast_host.gd` 复制到工程内。从源码接入时，把 `story_cast.gd`、`story_advisor.gd`、`story_worker.gd`、`gesture_player.gd` 和 `gesture_weights.gd` 放在同一个 `res://addons/gamecue_reader/` 目录下，将 `sample/cast_host.gd` 复制到 `res://samples/`。
2. Windows x64 下，在编辑器里将可信、版本匹配的 `GameCueStory` 整个文件夹放到 `project.godot` 旁。导出后放到游戏可执行文件旁。保留配套模型、依赖和许可证。脚本会校验工作进程的 SHA-256。文件缺失或校验失败时不会授权抬指。
3. 在对话控制器下添加名为 `CastHost` 的 Node，挂上 `cast_host.gd`。把 **Ling Index** 和 **Mei Index** 分别指向两位角色食指根部的专用 Node2D 旋转节点。将手指图像挂在各自节点下，按骨架方向设置 **Lift Degrees**。其他动画不要给这两个节点写旋转曲线。示例提供控制器，角色美术由你的工程提供。
4. 节点入树前设好世界和存档槽。下方示例挂到父节点。语音和字幕由原对话系统播放。每句台词结束时回传它开始时拿到的原始句柄。

```gdscript
extends Node

const Host := preload("res://samples/cast_host.gd")
@onready var stage: Host = $CastHost

func explain_bell() -> RefCounted:
    return stage.speak("ling", "shop", "lost_property", "explain", "emphatic",
        [0.87, 0.4, 0.14, 0.68, 0.82])

func greet_visitor() -> RefCounted:
    return stage.speak("mei", "shop", "first_visit", "welcome", "calm",
        [0.38, 0.43, 0.35, 0.12, 0.55])

func line_ended(speaker: String, handle: RefCounted) -> void:
    stage.end_line(speaker, handle)
```

五个数依次表示强调程度、语速、疲劳、熟悉度和精力，取值均为 0 到 1。返回空句柄表示没有安排可选动作。调试时可查看 `stage.cast.error`、`stage.actor("ling").status`、`stage.cast.position(stage.actor("ling"))` 和 `stage.actor("ling").reply_ms`。回复耗时不包含排队时间。

- 跳过台词时调用 `stage.interrupt("ling")`。过场中可用 `stage.set_allowed("ling", false)` 撤销许可。恢复许可后需要重新开始一句。暂停、失焦或移除角色会中断对应工作。只有关节仍保留组件最近一次写入的数值时，组件才会恢复原角度。
- 将 `stage.export_memory("ling")` 返回的非空字符串原样放进该角色已有的存档记录，沿用游戏的完整性校验。读档用 `stage.import_memory("ling", saved)`。两者都会中断该角色的动作。导入失败后须成功重载，或明确调用 `stage.clear_memory("ling")` 才恢复建议。世界、存档槽或角色不同，应分别注册。
- 用 `stage.bind_actor("jin", pivot, ["reserved"])` 加入其他角色。该角色离场前调用 `stage.unbind_actor("jin")`，同伴可继续说话。宿主退场时关闭工作进程。希望跨场景保留模型时，将宿主放在会被替换的场景上层。

## 接入自己的骨架

加载 `res://addons/gamecue_reader/story_cast.gd`，每个模型建立一个实例，调用一次 `start()`。也可用 `start_provider(callback)` 接入自定义后台推理函数，请限制耗时并确保请求之间不保留角色上下文。宿主只在主线程操作队列。用 `add_actor(world, save, speaker, traits)` 注册并保留返回的角色对象。世界、存档槽和人物 ID 使用 1–64 个 ASCII 字母、数字、句点、下划线或连字符。剧情标记和性格标签各占 1–32 个字符，性格最多八个且不能重复。请避免把台词正文和个人信息写进标记。

换句时调用 `speak(actor, now_ms, speaker, scene, plot, beat, tone, delivery)`。后续可选参数依次为许可、本句时长、重音时刻、过期时间、观察到的事件，默认分别为 true、4100 毫秒、910 毫秒、2350 毫秒和空字符串。每帧将缩放后单调递增的游戏毫秒数和当前许可传给 `tick(actor, now_ms, allowed)`。把返回值写入专用通道，最后一帧的零也要写入。只有渲染器确实使用本帧姿势时才调用 `confirm_visible(actor, handle, now_ms, allowed)`，时间与本帧采样一致。示例会核对绘制通知、关节角度和节点在视口中的位置。若需判断遮挡或像素覆盖，请接入游戏自己的可见性检查。

队列最多容纳八个请求，含正在推理的一个。换句会撤销该角色的旧请求，符合条件的新句排在末尾。仍沿用 500 毫秒请求间隔、1800 毫秒决策间隔和 18 秒重复保护。队满时报告 `queue_full`，不会自动重试。只有队首角色在自己的更新中重新通过许可检查，才能提交推理。游戏时间和实际经过时间都限制请求寿命，排队期间也计时。早到的回复等到重音。抬指只有在确认显示后才记入习惯，模型正式选择静止也会留下记录。

单人离场调用 `remove_actor(actor)`。宿主最终退出时调用一次 `close()`，使所有句柄失效，停止工作进程并等待线程退出。关闭后的实例不能重新启动。自定义后台函数须限制自身读写耗时，并响应取消信号。

## 离线检查

在本目录使用 Python 3.10 或以上版本。将 `$engine` 指向已安装的 Godot 4.8 控制台可执行文件，`$worker` 指向可信的工作进程目录。

```powershell
python -I -B -S check.py --engine $engine --worker $worker --out cast-audit
```

输出目录应尚未创建。省略 `--worker` 可只跑固定回复测试。用 `--kit <Godot 目录>` 检查已组装的开发包，用 `--scratch <已有目录>` 指定临时目录的上级。完整检查在无窗口的 SceneTree 里运行两个 Polygon2D 关节，共用一个真实 CPU 工作进程。检查覆盖视口内外的动作、打断、互换回调、冷却、存档隔离、队列上限和一人离场后的继续演出。无窗口检查不包含画面截图、美术评价和导出包测试。
