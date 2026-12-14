# 雨亭 · Unity 2022.3

[English](UNITY_RAIN_SHELTER.md) · [Godot 版](LOOKOUT.zh-CN.md) · [感知接口](PERCEPTION.zh-CN.md)

**0.8 新增**　玩家能看见两把伞，小梅能用哪一把，要看她此刻能辨认什么、获准使用什么。这个离线教学场景只用于游戏和虚拟角色。颜色选择和开伞动作由本地脚本处理，无需模型或网络，不控制现实设备。

## 打开雨亭

1. 在已接入 GameCue 包的空白测试工程里，打开 **Tools → GameCue AI → Studio**，点 **中文**，选择 **打开雨亭**。也可以直接选 **Tools → GameCue AI → Create perception playground**。
2. 按 **Play**，点一下 **Game** 视图。菜单会另开一个未保存的场景，保留原来的活动场景。再次打开会选中已有的雨亭。按 Play 时，所有已加载场景里的脚本都会运行。
3. 如果还加载了自带的雨夜小屋，可用 **回小屋** 和 **去雨亭** 来回切换。切换会取消待办动作，保留两个房间的进度。若之前在 Studio 指定过同伴，点 **选回之前的同伴** 可以重新选中它。

也可以在空场景里新建一个变换为默认值的空物体，添加 **GameCue AI → Perception Playground**。组件运行时生成相机、木台、竹帘、两把伞和铃声，停用时清理自有对象。相机和感知使用第 30 层，不改工程图层设置。项目已用该层时请单独测试。自定义渲染管线可在 **Paint** 指定纯色无光照着色器。示例离线运行，无需模型文件或额外输入包。

## 试一遍

1. 俯视相机能看到两把伞。小梅隔着竹帘，只听到微弱的铃声，辨不出方向，可操作目标为空。即使升帘，铃声也最多只能给出大致方向，不能指认某一把伞。
2. 按 **W** 升帘，输入框留空按 **P**，小梅会问选哪把。按 **1** 预览红伞，**2** 预览蓝伞。按 **C** 确认，在 2.4 秒内按 **Esc**，两把伞都会保持收起。
3. 再次选择并确认。在开伞前按 **X** 换成同色的新伞，旧确认就会失效。重新选择并确认，等待复核结束，伞面就会展开。

| 按键或按钮 | 操作 |
| --- | --- |
| A / D / F | 退到只能看见轮廓的位置、靠近、转身 |
| L / H | 响铃、收回或恢复使用许可 |
| T / R | 快进十秒让预览或已确认的动作过期、重置雨亭 |
| Esc / EN | 取消并清空输入、切换语言 |

可输入 `红伞`、`蓝伞`、`red`、`blue` 或留空，编辑中按 **Enter** 预览。改口或应用失去焦点会撤销旧请求。视线丢失后，方位记忆最多保留八秒。预览的十秒有效期包含最后的复核时间。[场景代码](../packages/com.lsm.gameai/Components/RainShelterSession.cs)在预览、确认和开伞前都会重新查询物理场景，核对对象、代次和使用许可。

## 验证

[Mono 测试](../tests/unity/RainShelterSmoke.cs)使用实际会话和视锥，遮挡结果由测试提供。要验证 Unity 物理碰撞，请将 [RainShelterEditorSmoke.cs](../tests/unity/RainShelterEditorSmoke.cs) 复制到已接入包的临时测试工程的 `Assets/Editor`，用已授权的编辑器运行。

```powershell
& $editor -batchmode -projectPath $testProject -executeMethod RainShelterEditorSmoke.Run -quit -logFile -
```

确认日志有 `GAMECUE_RAIN_SHELTER_EDITOR` 且退出码为 0。按钮、铃声和画面在 Play 模式检查。
