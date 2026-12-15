# 深夜调音台

[English](README.md) · [打开场景](../Godot/samples/night_mix.tscn) · [实测记录](report.json)

用大约 30 秒，让五个推子对准金色刻线。贝斯和雨声已经到位。电平表只做视觉演示，场景不录音、不发声、不改变设备音量，不保存输入，也不访问网络。

## 试一局

1. 点击 **把钢琴调高。**，或者自己输入后按回车。空心框指向 60，钢琴推子仍在 40。
2. 先别应用，接着说 **把它调低。**，再说 **换成鼓组。**。第一句的“它”指钢琴，第二句把目标换成了鼓组。现在只保留最后一次预览。点击 **应用调整**，鼓组才从 60 降到 40。
3. 点击 **查看撤销**，空心框会标出原来的 60。按 **确认恢复** 才写回，按 **Esc** 则放弃这次机会。
4. 想直接通关，点击 **重开**，依次预览并应用 **把钢琴调高。**、**把鼓组调低。**、**把人声静音。**。五路对准后，夜景里的两座电台会发出一道道信号。

也可以直接点击通道预览。调高或调低一次移动 20，静音归零。**锁定** 会立即收回编辑权限。开始输入就清掉旧预览和按钮。刚刚调整成功时，输入“撤销”或“撤回上一步”也能打开恢复预览。其他输入会放弃这次机会。文字不能授权写回。首次预览和随后两次改口共用 30 秒，调整核实成功后再开启独立的 30 秒撤销窗口。切出、隐藏或卸载场景会清除待处理操作。

## 在 Godot 4.8 运行

保留完整的 `Godot/addons`，其中应有 `gamecue_reader/speech.bin` 和 `undo_port.gd`。将以下四个文件一起放进 `res://samples/`。

- [night_mix.tscn](../Godot/samples/night_mix.tscn) 与 [night_mix.gd](../Godot/samples/night_mix.gd) 负责界面和输入。
- [night_mix_board.gd](../Godot/samples/night_mix_board.gd) 将真实的 `DialoguePort`、共享交互账本及 `UndoPort` 接到内存调音台。
- [night_mix_skin.gd](../Godot/samples/night_mix_skin.gd) 绘制乐器图标、夜景、电平表和推子预览。

打开场景后按 F6。建议视口设为 1440 × 810，拉伸模式用 `canvas_items`，宽高比选 `keep`。默认中文，设置 `chinese_ui = false` 可改为英文。嵌入演示程序时设置 `hosted = true`，连接 `switch_requested` 信号。F2 由外层程序处理，仅嵌入模式显示可点击的返回提示。

在套件根目录运行 `python mixing/check.py --engine "$GODOT_CONSOLE"`，传入已有的 Godot 控制台程序路径。加上 `--frames new-folder --width 1440` 会另开真实的屏幕外窗口，使用空音频驱动并保存六张画面。宽度可选 960、1280、1440、1920。加上 `--out result.json` 可新建检查报告。
