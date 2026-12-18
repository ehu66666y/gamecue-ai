# Unity 2022.3 渡船角色的小动作

[English](README.md)

角色说话时可以轻轻点头或抬一下食指。[动作偏好模型](../studio/studio.gch)最多提议一个动作，也可以跳过整句。后台剧情服务有权否决。通过后，内置 GesturePlayer 小模型按说话时的状态计算动作的力道和节奏。骨骼、动作许可、开口时机与可见性确认都由游戏掌握。

## 接到自己的角色上

1. 将开发套件里的 `CSharp/Runtime` 导入一次。把 [GestureDirection](../../direction/runtime/GestureDirection.cs)、[GestureHabits](../runtime/GestureHabits.cs) 和 [GestureRetention](../retention/runtime/GestureRetention.cs) 放在这些文件旁边，与 LocalStoryWire 编进**同一程序集**。已有的文件不要重复导入。
2. 把 [sample](sample) 复制到 `Assets/Ferry`，放在纯运行时程序集**外面**，保留其中的 `Editor` 目录。检查脚本和测试代码留在 Assets 外。将偏好模型复制到 Assets，改名为 `studio.txt`，拖入组件的 Profile。
3. 在带有 SkinnedMeshRenderer 的物体上添加 **GameCue → Ferry gestures**。进入播放模式前指定游戏相机、世界、存档槽和说话人。选一张同时绑定头部和食指的角色蒙皮。Humanoid 可以从上级 Animator 寻找 Head 和 RightIndexProximal。Generic 骨架或自定义手型请手动指定两个 Transform。若导入设置启用了骨架优化，请保留这两个骨骼的可访问性。
4. 按角色的绑定姿势调整**局部旋转轴**和带正负号的角度。建议食指起始时略弯。默认满权重点头绕局部 X 轴转 +7°，食指绕局部 Z 轴转 −19°。镜像骨架可能需要反向或换轴。组件在 Update 撤下自己上一帧的偏移，在 LateUpdate 读取动画基姿再叠加。避免其他脚本随后写入这两个关节。若其他系统已经改动关节，撤下动作时会保留对方的新姿势。

示例适用于单张角色蒙皮和按常规 Update 更新的 Animator。头手分开渲染、有约束的骨架或自定义动画图需要另接绑定与可见性判断。不要指向控制角色移动或碰撞的节点。替换骨架或相机前先中断动作。

## 离线排练

使用独立的排练角色，进入播放模式。选中组件，点击 **Start offline rehearsal**。检查器在本机线程中模拟同意或否决，不开端口、不启动外部程序、不写存档文件。结束排练或关闭检查器时释放这个线程。

* 勾选 **Prepare before speech**，点击 **Thank the ferryman**，在 3.5 秒内点 **Start speaking**。提前收到答复时角色会等到开口才动。**Revise line** 会立刻取消等待中的请求或撤下正在播放的姿势。
* **Explain the mooring rule** 会提议抬食指，**Listen for the bell** 会在本地跳过。勾选 **Veto proposal** 可让后台明确否决。示例不会把否决或超时记成一次看得见的动作。
* 只在 Game 视图里确实看见关节动作时点 **I see this motion in the Game view**。按钮要求指定的游戏相机在同一帧发出角色绘制回调。只看 Scene 视图或只取得正权重都不会记账。没有 OnWillRenderObject 的渲染管线可用下面的游戏回调。
* 用 **Capture in memory** 和 **Restore checkpoint** 在同一检查器会话内演练存取。每次决定后至少等 1.8 秒游戏时间。默认还有 18 秒防重复限制。想单独观察偏好模型的重复上限，可在进入播放模式前勾选 **Allow Repeat**。连续确认两次点头后再道谢，第三次将保持安静。

## 接入对话

在主线程传入游戏已批准且就绪的 StoryWorker。宿主可以用 `StartProvider` 启动可信提供方，也可以用 `Start(directory, pinnedSha256)` 启动经过核验的本地程序。跨帧检查 Ready。让导演独占这次请求的轮询与取消操作。宿主释放服务前先中断所有借用它的角色。正式构建不会自行启动服务，服务不可用时也不会擅自补播动作。

```csharp
// actor 为 GameCueSamples.GameCueFerry，worker 由游戏持有。
var preview = new LSM.GameAI.GestureDirection.Frame(actor.Speaker, "ferry_deck",
    "crossing", "thanks_the_cloud_ferryman", "grateful", revision, allowed, false);
var line = actor.Begin(worker, preview, new GameCueSamples.FerryDelivery(
    .52f, .46f, .12f, .78f, .55f)); // 重音、语速、疲劳、熟悉程度、精力
// 返回 null 就跳过。若已经开口，Begin 时把 speaking 设为 true。

// 在 LateUpdate 前提供当前对话状态。若中途发生变化，立即再调用。
actor.UpdateLine(line, new LSM.GameAI.GestureDirection.Frame(currentSpeaker, scene,
    plot, beat, tone, currentRevision, stillAllowed, speaking));

// 仅在游戏确认动作确实影响目标画面的回调中调用。
// 保留这次绘制对应的原票据和帧号，回调时原样传入。
actor.ConfirmVisible(lineForDraw, frameForDraw, gameCamera);

// 台词结束时。
actor.EndLine(line);
```

每次 Begin 都会替换前一行。改词、手持物改变或动作变得不可用时，更新非负修订号。说话人、场景、剧情、节拍、语气、许可或修订号变化，以及停止说话，都会取消本句动作。角色失去控制时设置 `actor.AllowGestures = false` 或调用 `actor.Interrupt()`。手被遮挡或角色不可见时不确认。过期、重复、已被其他脚本覆盖的姿势都不能取得回执。检查器里的相机信号只用来开放人工确认按钮。

## 随游戏存档

完成本帧回调后调用 `actor.Capture(checkpoint)`。**返回空串时保留上一份存档。** 按原始 LF 换行保存文本，并将它和游戏独立维护的检查点编号一起原子写入。读档时等组件启用后调用 `actor.Restore(text, expectedCheckpoint)`。恢复会取消未完请求，按当前游戏时间重新计算回执年龄。验证失败后停止新动作，直到重新载入有效数据。保持角色身份、偏好模型、动作目录和节拍顺序一致。[存档协议](../retention/README.zh-CN.md)说明了校验与过期条件。存档认证和防回滚由宿主负责。

## 在 Windows 上复核

在本目录使用 Python 3.10 或更高版本。`$kit` 指向包含 CSharp/Runtime 的开发套件根目录，`$unityEditor` 指向 Unity.exe，`$scratch` 是临时工作目录的上级目录。

```powershell
python -X utf8 -I -B -S check.py --kit $kit --editor $unityEditor --scratch $scratch
```

已用 Unity 2022.3.62f2c1 自带 Roslyn 按 C# 8 将警告视为错误，分别编译运行时、玩家组件和播放模式检查器。随附 Mono 通过 50 项托管检查，覆盖偏好模型、模拟答复、取消、动作曲线、四元数叠加、骨骼控制权、可见回调与读档。本次没有启动编辑器场景、实际骨架、相机、模型进程或游戏构建。骨骼轴向、遮挡与绘制回调时序仍需在使用者的角色上实测。
