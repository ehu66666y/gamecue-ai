# 开发回放记录 · Development replays

[用例、标签和运行命令](../README.md) · [首次口语回放](../voices/before.json)

每个链接指向一个进程的完整计分报告。每组只计一次对话，六种确认时序分别检查。主机之间比较去掉计时字段的摘要。这里的句子都已用于开发，不能当作新场景成绩。Unity 指编辑器外的 Mono。

Each link is the complete score report for one process. Six schedules exercise the same dialogue under different acknowledgement policies. The three hosts agree on the non-timing digest of each set. The sets informed development. Unity means the bundled Mono runtime outside the editor.

| 开发集 · Set | 正确 · Exact | 撤销 · Stop | .NET P95 µs | Godot P95 µs | Mono P95 µs |
|---|---:|---:|---:|---:|---:|
| 拟音和陶艺 · Foley and ceramics | 192/192 | 48/48 | [802.7](voice-dotnet.json) | [1,068](voice-godot.json) | [926.9](voice-unity.json) |
| 结果描述 · Effects | 224/224 | 12/12 | [469.5](outcome-dotnet.json) | [753](outcome-godot.json) | [551.5](outcome-unity.json) |

两组各有 96 次应提议动作。只有宿主能确认写入，测试使用模拟存档。效果组另外有 116 次必须拦截，其标签允许澄清、无动作或撤销。Godot 在第一组超过 1 毫秒。两组使用同一开发包，SDK 摘要以 `ddd3e170d439` 开头。

Both sets include 96 requested previews. Only the host can commit. The effects set has 116 additional blocked requests where clarification, no action or cancellation is acceptable. Godot exceeded 1 ms on the first set. Both runs used the SDK whose digest starts with `ddd3e170d439`.

## 超时记录 · Timeout

较早的 SDK `7b9c8c281b4e` 在[第一次运行](resumption-first.json)的第 66 条发生过一次读取超时。Mono 记录了 28,468.7 微秒，返回澄清，没有生成确认票，也没有写入。另五种时序返回的原因与首次不同。原测试因此失败。[单独重跑](resumption-isolated.json)同一个包的 144 条全部通过。原因未确定，超时和原始失败都保留。

An earlier SDK recorded a timeout on the 66th turn of a print-studio test. Mono measured 28,468.7 µs and asked for clarification without a token or write. The other schedules returned a different reason, which fails the stability check. The same 144 cases passed on an isolated replay of the identical kit. The cause is unresolved. Both reports are retained.
