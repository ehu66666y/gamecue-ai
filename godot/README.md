# GameCue AI · North Bay Ferry / 北湾渡口

**0.3.0** · Switch between Talk, Guide and Bag. The guide buttons work without weights. Type a destination to use the local embedding model, or press Stop before it replies. Search by item name offline or describe what you need with an embedder. [Test your command table](https://github.com/ehu66666y/gamecue-ai/blob/main/docs/COMMAND-CHECKS.md).

**问船、带路、行囊**三个入口在场景上方。带路按钮不需要模型。接好向量模型后可以输入“带我去坐船”，随时可直接停步。行囊支持按名称查找，有向量模型时可以问“能挡雨的东西”。[检查角色口令](https://github.com/ehu66666y/gamecue-ai/blob/main/docs/COMMAND-CHECKS.md)。

**LSM** · Godot 4.8 · Partly developed with AI assistance / 部分内容使用 AI 辅助 · [Apache-2.0](addons/gamecue_ai/LICENSE.md) · [NOTICE / 署名](addons/gamecue_ai/NOTICE.md)

## English

Open `project.godot` in Godot 4.8 and press F5. Ask Cen a question using the presets or the input box. The top-right button switches languages. This project runs using the authored fallback until a provider is registered. It includes no neural weights or native inference binaries.

- `data/ferry.en.json` and `data/ferry.json` use the same event and route IDs.
- `demo/ferry.gd` handles the interface and calls the [GameCue AI addon](addons/gamecue_ai/README.md).
- Use `godot --headless --path . --script res://tests/check.gd` for the local checks.
- To ship AI inside a Windows game, use `scripts/export_windows.py` from the full source repository. The standalone developer project archive contains only the Godot files.

## 简体中文

用 Godot 4.8 打开 `project.godot`，按 F5，点击问题或在输入框里问阿岑。右上角切换语言。此工程在未注册模型时使用预写保底台词，不含模型权重与原生推理库。

- `data/ferry.json` 和 `data/ferry.en.json` 使用相同的事件与路由 ID。
- `demo/ferry.gd` 管理界面并调用 [GameCue AI 插件](addons/gamecue_ai/README.md)。
- 在本目录执行 `godot --headless --path . --script res://tests/check.gd` 运行本地测试。
- 将 AI 随 Windows 游戏交付时，请使用完整源码仓库里的 `scripts/export_windows.py`。独立开发示例包只包含 Godot 工程。
