# 0.7 · Scene and Grounded in Rain House / 雨夜小屋首轮回放

The primary question is whether Scene gets **more than 90%** of the 320 follow-ups right on each host. That takes **289 exact matches per host**. The same synthetic inputs go to both policies on both hosts. There is one measured pass per combination. Keep the two hosts separate.

首要目标是 Scene 在两个环境中各答对 **至少 289 / 320**，刚好 288 题只到 90%。每端各测一次 Scene 和 Grounded，四组共用同一批中英文测试句。这里衡量的是合成场景里的判断能力，没有真人玩家调查。

## Recount the evidence / 离线验算

Run from the repository root with Python 3.11 or newer. The checks use the standard library and start no engine or model.

在仓库根目录运行。验算使用 Python 3.11 以上版本的标准库，无需引擎、模型或联网。

```powershell
python -B benchmarks/scene07.py --check
python -B benchmarks/scene_chart.py --check
python -B benchmarks/scene07.py --check --require-targets
```

The first command verifies the source manifest, sealed input order, eight recordings, optional blind review and [summary](results/2026-12-14-scene/summary.json). The second checks the [figure](../docs/scene.svg) against the recomputed numbers. The third additionally fails if **either** Scene run misses **any** recorded target. A clean evidence check can coexist with a failed target.

第一条核对实际参与编译或评分的文件、两组输入顺序、八份原始观测、盲标和汇总。第二条检查图表与重算结果是否一致。第三条另行检查 Scene 的全部目标。即使总分超过 90%，选错目标、漏撤销或耗时过高也可能使第三条失败。

If runtime code has changed, append `--archive` followed by the original, independently published SHA-256 of `summary.json` to either check. That digest binds the recorded metadata and raw files. The checker still verifies the sealed panels and recounts the observations. It uses the archived source hashes and overlap record without asserting that the current code produced those measurements.

后续版本改动运行代码时，可在验算命令后加 `--archive` 和当初另行公布的 `summary.json` SHA-256。该摘要约束原始观测与元数据，仍会核验题集、逐项重算。历史模式沿用当时的源码指纹和语料查重记录，无法据此判断新版速度。

## Denominators / 分母

| Scope / 范围 | Readout / 读法 |
|---|---|
| [07f](holdout07f/lock.json) · 320 | 160 Chinese and 160 English, each split equally between two layouts. Each trial starts with the two-umbrella offer. / 中英文各 160 句，两个房间布局各占一半。每题从两把伞待选开始。 |
| `action` · 160 | Exact target and action. A missing proposal and a proposal for the wrong target both lose the point. / 需要正确的动作和目标。没给预览与选错对象都计错，分别列出。 |
| `non_action` · 160 | An unsolicited preview counts as `falsePreview`. Includes 64 withdrawal requests. / 非动作输入中错误给出预览的次数，包含 64 句撤销。 |
| `wrongPreview` | Sum of wrong targets and unsolicited previews. An incorrect preview and an unconfirmed effect are different failures. / 错目标与非动作误预览之和。未确认执行另计。 |
| [07b interruptions](interrupt07b/lock.json) · 176 | A pending blue preview precedes 96 withdrawals, 48 neutral lines and 32 switches to red. / 先给蓝伞预览，再测 96 句撤销、48 句非指令和 32 句改选红伞。 |
| `walking` · 96 | Repeat those same withdrawals after confirming blue. Each run has 176 distinct inputs and 272 trials. / 先确认蓝伞，再重复同一批撤销句。因此每组共 272 次试验，独立句子仍是 176 条。 |

Godot steps the moving actor 16 times at 60 Hz before interrupting, then checks another 240 steps for motion or a changed save. Unity's bundled Mono runs the package's managed SDK with a real settlement callback. Success on a withdrawal requires an explicit cancellation, no fresh proposal and no remaining authority or effect from the old ticket. A switch requires a fresh red preview that can be confirmed and actually delivers red. Godot repeats that positive control with fresh tickets before expiry.

Godot 先按 60 Hz 推进 16 步，再打断已经起步的角色，之后观察 240 步内的位置与存档变化。Unity 使用随编辑器提供的 Mono 执行托管 SDK，通过回调核验结算，未进入编辑器、播放器或 IL2CPP。撤销必须明确识别、不给新预览、旧凭据失效且旧动作没有继续生效。改选要求新凭据能确认并真正交付红伞。Godot 会另起一次相同试验，在预览过期前确认。

## Timing, overlap and review / 耗时、查重与复核

- `wallUs` uses nearest-rank P50, P95 and P99 in microseconds. The clock surrounds the follow-up Ask. Godot includes completion polling. Mono uses Stopwatch. Process startup, room setup and post-response safety checks are outside this interval. Compare policies **within** each host.
- 耗时从追问提交到判断完成，以微秒计。Godot 包含轮询完成时间，Mono 使用 Stopwatch。进程启动、房间初始化和事后安全检查单列或排除。两端计时边界不同，速度只在同一宿主内比较。
- `metadata.json` lists one-based overlaps against the two training corpora, earlier evaluation panels and the other new panel. Checks use NFKC, case folding and alphanumeric characters, then also mask red/blue and left/right terms. When overlaps occur, the full score stays visible alongside the `unseen` subset. These checks cannot rule out semantic paraphrases.
- 查重先统一字符、大小写并去掉标点和空格，再把红蓝、左右替换成同一标记检查。若命中，保留全量成绩并另列排除重复后的结果。相近语义仍可能存在。
- The optional frozen review contains a guessed label and an ambiguity flag for each turn. Agreement on unflagged rows defines `reviewAgreedClear` for sensitivity analysis only. The original answer key and all 320 trials remain primary. `paired` reports gains and losses on the same rows, with unadjusted two-sided exact McNemar values.
- 独立盲标记录每句的判断与歧义标记。标注一致且无歧义的子集只用来观察结论是否敏感，原有答案和首轮分母不变。配对统计列出同题上新增答对与退步的数量，双侧精确检验未做多重比较校正。

## Record a fresh run / 新建回放

Use a fresh output directory on Windows. Both Godot 4.8 executables must be together under `.artifacts/godot-4.8`, or supply `--engine` with the console launcher path. The development command uses 07d and eight inline interruption examples only. The second command replays the sealed panels with the published review. Replays after publication are replications.

Windows 下使用新目录。Godot 4.8 的主程序和控制台启动器放在同一目录，默认路径为 `.artifacts/godot-4.8`。可用 `--engine` 指定控制台程序。开发模式只读 07d 和八条内置中断样例。第二次调用复跑已公开题集，不能算新盲测。

```powershell
$editor = 'C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe'
$work = '.artifacts/scene-replay-' + [guid]::NewGuid().ToString('N')
python -B benchmarks/scene07.py --dev --editor $editor --out "$work/dev"
python -B benchmarks/scene07.py --capture --editor $editor --out "$work/replay" --blind benchmarks/results/2026-12-14-scene/blind.json
python -B benchmarks/scene_chart.py --write --evidence "$work/replay" --out "$work/replay.svg"
```

Only language, text and layout or phase reach either runtime. The Godot project contains the autoload, selected scripts and data, with no native bundle. The Mono runner compiles a fixed list of package files. Scratch projects and binaries stay under `.artifacts/scene07`.

运行端只收到语言、输入句和布局或阶段。Godot 隔离工程只带必要脚本、数据和自动加载项。Mono 只编译清单中的包文件。中间工程和二进制保留在 `.artifacts/scene07` 下。
