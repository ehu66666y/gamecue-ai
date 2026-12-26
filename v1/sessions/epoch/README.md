# 对话会话边界 / Dialogue session boundaries

每次调用 `SetGlossary` / `set_glossary` 后，必须重新开始输入。即使换回原对象，旧草稿也只返回 `stale`，原提问、修改记录和待确认操作随之失效。Godot 的 `configure` 同样会结束会话，失败后重新配置成功才能继续。换世界或推进存档代号可以重启端口时钟，同一世界内单独换词表仍需保持时间递增。撤销已落地的操作由独立的 `UndoPort` 处理，切换账本时要换绑对应的撤销端口。

Start a fresh input after every glossary assignment, even when restoring the previous object. Old drafts return `stale`. Offers, edit history and pending actions expire. Godot also retires the session on every `configure` attempt and blocks new input until configuration succeeds. A new ledger or save epoch can restart the port clock. A vocabulary change alone cannot. Bind a separate `UndoPort` to the active ledger for reversing completed effects.

## 离线复验 / Offline check

从项目根目录运行，指定新输出目录。Run from the repository root with a fresh output directory.

```powershell
python -I -B -S v1/sessions/epoch/check.py --kit $devkit --out $fresh --engine $godot --editor $unity
```

默认用 .NET 10，`--engine` 和 `--editor` 分别加测 Godot 4.8 和 Unity 2022.3 的 Roslyn 与 Mono。仅在验证尚未接入此层的包时加 `--patch`，改动只写入测试副本。测试输入见 [examples.json](examples.json)。

.NET 10 runs by default. Optional flags add Godot 4.8 and Unity 2022.3's bundled Roslyn and Mono without launching the editor. Add `--patch` only for a kit built before this layer. It modifies the scratch copy alone. The [five test inputs](examples.json) exercise two targets.
