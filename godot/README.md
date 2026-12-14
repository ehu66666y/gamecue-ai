# GameCue AI · Rain House / 雨夜小屋

These small teaching scenes show how to integrate one feature at a time. Test your maps, vocabulary and device budgets separately. Press **F5 → Rain Shelter**, then **W** to raise the blind, **P** to preview, **C** to confirm and **Esc** to interrupt. The [shelter](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/LOOKOUT.md) demonstrates partial sight and sound with rules alone.

这些场景是刻意简化的教学示例，便于逐项接入。实际应用要另测地图规模、语言和设备开销。按 **F5 → 去雨亭**，按 **W** 掀帘、**P** 预览、**C** 确认、**Esc** 中断。[雨亭](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/LOOKOUT.zh-CN.md)只用规则演示角色看得见、听得见哪些事物。

**0.8.0** · Ask for an umbrella, tap Breakfast, then say “Closest to you”. Play Carry logs and use an arrow key to interrupt before the camp boundary. The plain project handles direct references and scripted facts. The optional Review build adds a local decoder for indirect requests.

先说“递给我一把伞”，问“明天早上吃什么”，再说“递给我离它近的那一把”。试送柴时方向键可接管，到门前必须确认。基础工程可离线判断远近，Review 版可额外复核“拿把伸手就够得着的”。

Press **F8** after a turn to save its text and scene locally. Open the resulting `user://gamecue-*.local.json` file in the editor’s **GameCue Studio** panel. It contains player text. Review before sharing.

一句话处理完后，按 **F8** 在本机保存输入原文和场景。打开 Godot 编辑器底部的 **GameCue Studio** 面板，载入 `user://gamecue-*.local.json`。文件包含玩家原话，请先检查再分享。

**Rain House** · Press F5. Ask for an umbrella, choose red and lock the case before confirmation. Click Aisle while Mei heads to the door. Swap layout to try new object IDs without training. Select Ferry to try the earlier scene. The plain project includes no model weights.

按 F5 进入小屋。先点“递给我一把伞”，点红伞，再点“红伞柜”落锁，最后按确认。也可以让小梅走向门口，途中点击“过道”放下木箱。切换布局会重建物品并清空这张地图的交付记录。点击“去渡口”进入旧示例。

**Rain House ▾ / 雨夜小屋菜单** · F6 saves, F9 restores. Try optional hints after a failed action. Enter Rain Market for one hundred pedestrians and press Home to return. 勾选“点击小梅获取提示”，失败后三秒内点击小梅。进入百人避雨场景，空格降雨，Home 返回。

**North Bay Ferry / 北湾渡口** · Switch between Talk, Guide and Bag. A typed direction previews a destination. Press its button to move. The guide buttons work without weights. Search by item name offline or describe what you need with an embedder. [Test your command table](https://github.com/ehu66666y/gamecue-ai/blob/main/docs/COMMAND-CHECKS.md).

**问船、带路、行囊**三个入口在场景上方。接好向量模型后输入“带我去坐船”预览目的地，点击按钮才会出发。手动控制不需要模型。行囊支持按名称查找，有向量模型时可以问“能挡雨的东西”。[检查角色口令](https://github.com/ehu66666y/gamecue-ai/blob/main/docs/COMMAND-CHECKS.md)。

**LSM** · Godot 4.8 · Partly developed with AI assistance / 部分内容使用 AI 辅助 · [Apache-2.0](addons/gamecue_ai/LICENSE.md) · [NOTICE / 署名](addons/gamecue_ai/NOTICE.md)

## English

Open `project.godot` in Godot 4.8 and press F5, then select Ferry. Ask Cen a question using the presets or the input box. The top-right button switches languages. This project runs using the authored fallback until a provider is registered. It includes no neural weights or native inference binaries.

- `data/ferry.en.json` and `data/ferry.json` use the same event and route IDs.
- `demo/ferry.gd` handles the interface and calls the [GameCue AI addon](addons/gamecue_ai/README.md).
- Use `godot --headless --path . --script res://tests/check.gd` for the local checks.
- To ship AI inside a Windows game, use `scripts/export_windows.py` from the full source repository. The standalone developer project archive contains only the Godot files.

## 简体中文

用 Godot 4.8 打开 `project.godot`，按 F5，选择“去渡口”，点击问题或在输入框里问阿岑。右上角切换语言。此工程在未注册模型时使用预写保底台词，不含模型权重与原生推理库。

- `data/ferry.json` 和 `data/ferry.en.json` 使用相同的事件与路由 ID。
- `demo/ferry.gd` 管理界面并调用 [GameCue AI 插件](addons/gamecue_ai/README.md)。
- 在本目录执行 `godot --headless --path . --script res://tests/check.gd` 运行本地测试。
- 将 AI 随 Windows 游戏交付时，请使用完整源码仓库里的 `scripts/export_windows.py`。独立开发示例包只包含 Godot 工程。
