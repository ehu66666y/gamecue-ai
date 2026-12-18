# 每次只请剧情模型审核一个动作

[English](README.md) · [C# 8](runtime/GestureTendency.cs) · [Godot 4](runtime/gesture_tendency.gd)

玻璃匠发现气压表的裂纹，两个候选动作得分相同。他一只手正扶着表盘，游戏可以排除需要那只手的动作。两种姿势都能做时，先看编剧给的优先级，再看哪一个更久没有出现过。仍然无法区分就让原动画继续播放。

`GestureTendency` 供直接使用 `GestureDirection` 的游戏选用。每句台词开头只选一次，剧情模型最多审核一个动作，可以明确选择静止。台词和基础动画立即开始。逐帧回调沿用原来的采样和可见性确认逻辑。

## 先看现有项目用的哪条路径

| 入口 | 当前行为 | 建议 |
| --- | --- | --- |
| `StoryAdvisor` | 顾问按目录顺序给出合格动作，正整数表示第几个，零表示静止 | 多动作游戏可使用已有的 `GestureDirection` 做映射 |
| `GestureDirection` | 全量委派时按 ID 排序。收到评分表时只提交一个动作，同分按 ID 字典序取第一个 | 需要消除同分时的命名偏好、限制可用肢体或预留演出时间时使用本模块 |
| 《第三声铃》的 `GestureRetention` | 每句开头计算一次习惯分，已有零个或一个候选。空表跳过请求。它独自维护导演、记忆和检查点 | 保持单个所有者。将来若选用此功能，应在该组件内部评分后、提交前接入，保留原有计时、跳过状态和回执处理 |
| 《灯下拾遗》的动作导演 | 本来就只审核一个动作，用有容量上限的队列共享工作器 | 继续沿用现有实现 |

新增代码没有改动上述入口或存档格式。即使演员列表顺序固定，模型也可能偏爱第一项。单候选审核消除了这一次多选的位置差异，模型依然可能偏爱接受或拒绝。

## 接入时机

把对应的 runtime 文件放在 `GestureDirection.cs` 或 `gesture_direction.gd` 旁。一个演员只用一个导演。每次新台词开始时刷新动作权限，重新选取并立即调用一次 `Begin`。请勿跨台词复用选择结果。

```csharp
var plan = GestureTendency.Choose(catalog, scores, allowedPriorities, played,
    remainingMs, reserveMs, minimumMs);
var ticket = plan.Begin(direction, worker, nowMs, frame);
```

```gdscript
const Gate := preload("res://addons/gamecue_reader/gesture_tendency.gd")
# 以下两行放在台词开始事件中。
var plan := Gate.choose(catalog, scores, allowed_priorities, played,
        remaining_ms, reserve_ms, minimum_ms)
var ticket := plan.begin(direction, worker, now_ms, frame)
```

- `catalog` 与存档对应，包含 1–8 个 ID。两张表的值为 0–1000 的整数。作者优先级缺项或为零，一律排除该动作。其余先看本地评分，再看作者优先级，最后比较上次实际出镜的位置。三项都相同就跳过。
- `scores` 可以来自 `GestureHabits.Scores`。只有剧情模型的项目也可传游戏自己的动作分数。空表表示没有提议，空指针表示参数无效。两者都不会变成全目录委派。
- `played` 为这一存档、这一演员按从旧到新排列的最多 64 条确认记录。已见证的静止可写成 `none`。建议、超时、没出现在画面上的姿势均不计入。
- 剩余演出时间减去动作预留时间，最多取 15,000 毫秒。若低于项目实测的最短审核预算，跳过本次请求。跳过时仍用空工作器调用导演，撤销上一句并刷新场景，可记录显式观察。这样不会占用请求间隔。
- 计划状态为 `review`、`no_candidate`、`blocked`、`tie`、`budget` 或 `invalid`。计划只供本句审核。工作器不可用、答复太晚、模型拒绝或票据为空时，继续原有演出，附加层归零，不补发请求。顾问仍会做内部资格检查。若此时才发现首选动作因重复而不可用，可能消耗一次 500 毫秒请求间隔。选择器无法查看顾问的私有候选集合。

拿到票据后沿用原来的 `Tick`、打断和 `ConfirmVisible`。有效的零回复会进入近期记忆，现场确认的静止才可进入周记忆。真实出镜后才写入已播放动作。跳过不写静止。《第三声铃》保留最多八周的 64 条回执。原有的 1.8 秒决策间隔、重复策略、2 秒可见回执窗口和台词版本检查保持有效。

## 离线检查

把本目录作为 Developer 下的 `tendency` 目录。在 Developer 运行以下命令。需要 Python 3.11 以上和 .NET 10 SDK。可将 `$godot` 指向 Godot 4.8 控制台程序，省略 `--engine` 则只测 .NET。两个输入路径也可分别指向解压后的开发包和导演运行时目录。

```powershell
python -I -B -S -X utf8 tendency/check.py --kit DevKit --direction direction/runtime --engine $godot
```

测试包括 240 个顺序排列和 25 个边界输入。两轮倒序目录比较首次请求和包含周记忆的后续请求。内存回调模拟明确静止、已准备但被新台词打断的动作及过期回执。计时只统计 8 个动作、64 条历史下的 2,048 次预热后选取均值。没有启动本地剧情模型或渲染角色，无法从这些结果推断模型偏好、动画质量或实际帧延迟。
