# Dialogue reservations · 对话目标占用

These 21 disclosed development cases replay two actors on one world clock.
Both hosts use the real Developer kit reader and ledger. The effect callback
records the actor, verb, target ID and generation in memory. No game save is used.

这 21 个公开开发用例让两名角色共用世界时钟和账本，调用开发包中的实际读取器。
效果回调只在内存里记录角色、动作、目标 ID 和对象代次，不接触游戏存档。

Run offline from this directory with Python 3.11+ and a trusted local kit.
Set `$kit` to the folder containing `DevKit` and `$engine` to the Godot 4.8
console executable. The .NET 10 SDK command works alone in CI.

在本目录用 Python 3.11+ 离线运行。把 `$kit` 指向包含 `DevKit` 的可信本地开发包，
`$engine` 指向 Godot 4.8 控制台程序。CI 可单独执行第一条命令，只需 .NET 10 SDK。

```powershell
python -ISB -X utf8 check_reservations.py --developer $kit --host dotnet --record .\run-dotnet
python -ISB -X utf8 check_reservations.py --developer $kit --host godot --engine $engine --record .\run-godot
```

Use a new `--record` directory for every run. Use `--host both` with `--engine`
for a combined run. The runner checks kit inputs against its manifest and uses
the kit's offline NuGet configuration. A failed check exits nonzero.
Compare `expected.json` with `<host>/trace.json`. Each `<host>-report.json`
lists mismatches by case and zero-based step in `<host>/plans.json`.

每次运行都要指定新的 `--record` 目录。可用 `--host both` 和 `--engine` 一次跑完两端。
脚本校验开发包输入的清单哈希，使用包内离线 NuGet 配置。检查失败时返回非零退出码。
`expected.json` 保存预期，`<host>/trace.json` 保存实测。
`<host>-report.json` 按用例列出差异，步骤编号对应 `<host>/plans.json`，从 0 开始。

| Checks | 验证内容 |
| --- | --- |
| Revisit by ID despite duplicate labels. Reject changed generations or aliases. | 同名目标按 ID 回退，换代或别名交换后拒绝沿用。 |
| Release on the earlier deadline. Offers, edits and history keep the original window. A fresh preview may outlive an earlier ticket. | 对话窗口与交互有效期先到者生效。提问、编辑和回退不续期。窗口内旧票失效后可重新预览。 |
| Stop during authorization or effect, reject nested ledger cancellation and stale or repeated writes. | 授权或执行时允许停止，拒绝重入账本取消、过期写入和重复写入。 |
| Reject backdated drafts and offers before observing a frame. | 落后于世界时钟的草稿或提问必须在读取场景前被拒绝。 |
