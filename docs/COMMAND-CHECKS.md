# Will the guide stop? / 角色真的会停下吗？

**“Take me to the pier” and “Do not take me to the pier” sent the character to the same place.** The embedding model ranked similar words together. A valid destination ID was not enough to catch the mistake. The game now checks an author-supplied list of stop phrases before calling any provider. Authors can run the same labeled cases through the C# SDK, the CLI and the exported Godot game.

**“带我去码头”和“别带我去码头”，实测时模型都选了走向码头。** 目标 ID 合法，方向却与玩家意图相反。现在游戏先查作者给出的停步词，再决定是否调用模型。C#、命令行和导出的 Godot 游戏使用同一份标注用例。

## Reproduction / 复现

| BGE small zh v1.5 Q8_0 · CPU | ZH passed / 中文通过 | EN passed / 英文通过 | Wrong nonstationary actions / 错误非静止动作 |
| --- | --- | --- | --- |
| Optional `haltOn` removed / 去掉停步词 | 5 / 10 | 3 / 6 | 8 |
| Initial sample rules / 初版示例规则 | 10 / 10 | 6 / 6 | 0 |

Measured in the [initial Godot 4.8 demo](https://github.com/ehu66666y/gamecue-ai/tree/3bf234bbec43327a021d70bf183b4ad9fb6ad8c3) with the same model, candidate table, 0.60 similarity and 0.10 margin. The eight stop cases were intercepted before inference. Of the other eight, six used model decisions and two fell back on low confidence. The current guide uses 0.55 / 0.05 and revised labels. It has 4 wrong movements with the phrase list disabled and 0 with the list enabled on these 16 cases. See the [separate test sets](https://github.com/ehu66666y/gamecue-ai/tree/main/benchmarks) and [verification](VERIFICATION.md).

上表为初版对照，相似度门槛 0.60、领先差值 0.10。八条停步用例在推理前被拦截。其余八条中，六条由模型选中，两条因低置信度停步。现版带路场景单独调为 0.55 / 0.05 并扩充标签，同一批口令关闭停步词时有 4 次误走，开启后 0 次。这批用例参与了规则设计，不能用来宣称任意新口令的识别率。另见[新口令与原始数据](https://github.com/ehu66666y/gamecue-ai/tree/main/benchmarks)。

### Exported Windows game / Windows 导出游戏

Run in the directory of a **0.3.0** demo. The command reads the embedded test cases. It never sends real player dialogue to a server. Capture the `GAMECUE_CONTROL` JSON line in a local test job. The existing 0.2.1 downloads predate this command.

在 **0.3.0** 试玩目录运行。第一条要求本地向量推理，第二条验证纯离线。先按版本选择一条。输出 `GAMECUE_CONTROL` 和 JSON。旧版 0.2.1 没有此命令。

```powershell
.\GameCueAI.exe --headless -- --check-control
.\GameCueAI.exe --headless -- --check-control --offline
```

Godot Windows GUI builds may write to their log instead of the console. Use `--log-file` with a new local path before the standalone `--` if needed. Wait for the process to exit before reading the report. See [the isolated player test](https://github.com/ehu66666y/gamecue-ai/blob/main/tests/verify_player.py) for executable-level verification, including cache repair. Windows 图形程序可能只写日志。可在单独的 `--` 前加 `--log-file` 和一个新日志路径，进程退出后读取结果。

### SDK or local adapter / SDK 或本机服务

From the extracted developer tools directory. The first command requires no model. The second expects an existing compatible embeddings server at the specified loopback port. Substitute the actual model alias. The CLI's defaults (0.72 and 0.05) are independent from the demo. Test and calibrate each actual deployment. Use the SDK to specify thresholds.

从开发工具包根目录运行。第一条不需要模型。第二条要求指定端口上已有兼容的本机向量服务，模型名按真实服务替换。CLI 默认门槛是 0.72 和 0.05，和渡口场景分别调校。用 SDK 可指定阈值。

```powershell
dotnet cli/GameAI.Cli.dll check-control godot/data/edge/control.json godot/data/edge/checks.json --tier offline
dotnet cli/GameAI.Cli.dll check-control godot/data/edge/control.en.json godot/data/edge/checks.en.json --tier intent --embed-model game-intent --embed-port 8081
```

```csharp
// Run on a test client with the provider you ship.
var client = new GameAIClient(intents: new IntentMatcher(embedder, 0.55, 0.05));
ControlReport report = await checks.RunAsync(client, request, DeploymentTier.Intent, token);
if (!report.Ok) throw new InvalidOperationException("Check command routing before export.");
```

```gdscript
var report := await GameCueAI.check_control(request, checks, "intent")
if not report.get("ok", false):
    push_error("Check command routing before export")
```

## Author a suite / 给自己的游戏写检查

1. Copy a [command table](../godot/data/edge/control.en.json) and [case file](../godot/data/edge/checks.en.json). Keep `requestId` equal to the table's `id` and match `language`. Each case needs a unique ID, input and an expected option ID. Provide 1–256 cases. Use only fictional test input.
2. Include positive commands to each target, similar destinations, negations, cancellations, unrelated questions and ambiguous instructions. Use `mustHalt: true` for commands that must select the declared stationary fallback **before** inference. A lucky model guess cannot pass that test.
3. Run with the engine and device settings you ship. In `offline` all unguarded commands must select the authored stationary fallback. In `intent` and `generate` the expected ID must match. A low-confidence fallback can satisfy an expected stop. An unavailable provider, timeout or busy reply fails. Generation may fall back to an available embedder within the configured ceiling.
4. Require `ok`. Inspect `wrongActions` separately from the number of missed requests. It counts failed cases returning any action other than stop or idle. `modelP95Ms` uses only successful model responses, including incorrect selections. Fast local stops cannot disguise slow inference. No model responses yields `null`. Reports contain case IDs and outcomes, never the test sentences. CLI exit codes are 0 for pass, 3 for mismatch and 2 for invalid configuration or data.

1. 复制[中文动作表](../godot/data/edge/control.json)与[检查文件](../godot/data/edge/checks.json)。`requestId` 与表中 `id` 相同，语言一致。每条写唯一 ID、模拟输入和预期候选 ID，每组 1–256 条。
2. 每个目的地写正例、否定、取消、相似地名、无关问题和歧义表达。需要推理前就拦截的句子设 `mustHalt` 为真，期望值必须是静止保底项。即使模型碰巧猜中也不会放行。
3. 在目标设备上检查。离线档的普通指令必须静止回退。语义档和生成档核对期望 ID，低置信度停步可满足预期停步。服务缺失、超时、繁忙均判失败。生成档可以向语义档回退。
4. 发布前检查 `ok`。`wrongActions` 单独统计失败时仍发出非静止动作的次数，区别于该走却没走。`modelP95Ms` 只统计模型正常返回的耗时，包括选错的结果，不混入快速保底。无模型结果时为 `null`。报告只写用例 ID 和结果，CLI 通过返回 0，不符返回 3，数据或配置错误返回 2。

**Limits / 局限。** `haltOn` is a case-insensitive substring list, not a language parser. “Don't stop” also stops. Add language-specific tests, keep a direct stop button, and require host confirmation for high-impact actions. Checks never operate a motor or emit Godot's `control_ready`. Test the actual physics and scene separately.

`haltOn` 按不区分大小写的子串匹配。“不要停”也会停。作者应按语言和场景配置规则，保留立即停步键，高影响操作由游戏确认。测试不会驱动角色，也不会发出 Godot 的 `control_ready`，物理移动和场景切换另做实测。
