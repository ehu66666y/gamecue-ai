# Focus · Paired Scene test / 第八轮 Scene 配对测试

[中文](#中文) · [Run and verify / 运行与复核](#commands) · [Harness](focus07.py) · [Input seals](focus07-lock.json) · [Figure generator](focus_chart.py)

## English

**Which decisions changed on the same sentence?** A higher total can hide lost cancellations or a new wrong preview. Compare G (`34da6bc`) and Focus on H, then inspect interruptions on D. Each host gets its own pair of results. Both builds use the offline Scene adapter in Rain House. This study covers synthetic language in two layouts. It cannot establish player success rates, performance in other games or the behavior of the separate LiveCommands parser.

### What is paired

- **H** has 320 Chinese and English prompts per build and host, including 160 action requests and 64 withdrawals. Compound and review subsets overlap the main categories. The game receives language, text and layout. The locked review covers that exact projection. Review disagreements and ambiguity flags stay in the primary denominator. The original key determines correctness.
- **D** starts with 176 distinct messages against a pending preview. The 96 withdrawals run again after confirmation, giving 272 trials. A replacement must preview and settle the new target. A neutral reply must avoid a preview and an explicit cancellation. Every old ticket must fail when retried.
- **Order** is Godot G, Godot Focus, Mono Focus, Mono G for turns, then the same order for interruptions. All eight traces must exist before scoring. The [G harness](revision07.py) and [Scene scorer](scene07.py) preserve the original checks. `paired` counts newly correct and newly incorrect answers to the same H prompt. The two-sided exact p-value uses only these discordant pairs, with no adjustment for multiple comparisons.

### What stays fixed

[focus07-lock.json](focus07-lock.json) pins input hashes. The [H builder](holdout07h/build.py) supplies the earlier panels through G and interruption C, including 1,651 development fingerprints. The metadata breaks those fingerprints out again as `secondaryDevelopment`. The harness also compares the two new panels to each other, both language files in `scene` and `turn_roles`, 256 transfer inputs and 275 command regression inputs. The latter two contribute only text from field three.

Comparison uses NFKC, case folding and alphanumeric characters. A second pass masks colors and directions. `metadata.json` lists one-based matches separately from masked-only matches. The union of matching IDs determines exclusions in `unseen`. The full score always stays visible. Both trials for a repeated withdrawal inherit its source ID.

The G summary pins its source manifest. During recording, local Git blobs must match it and the compiled G binaries must reproduce its hashes. Both trees use the same staged files, drivers, compiler flags and tools. Only `ScopedTurns.cs`, `SceneData.cs`, `SceneIntent.cs`, `scene_data.gd` and `scene_turns.gd` may differ in that runtime. Fit's `scene_*.py` sources are fingerprinted separately.

## 中文

**同一句话，新版改对了哪些，又改错了哪些？** 先看 G 版（`34da6bc`）与 Focus 在 H 轮的逐句得失，再看 D 轮旧动作有没有被撤销。两版都使用雨夜小屋的离线 Scene 接口，Godot 和 Unity Mono 各自统计。测试使用两个布局和中英文合成句，不能据此推断真人体验、跨游戏表现或独立的 LiveCommands 解析效果。

- **H 轮**每个宿主、每个版本各测相同的 320 句，其中动作请求 160 句、撤销 64 句。复合句和复核子集与主分类有交叉。游戏与独立盲审收到的是同一批语言、原句和布局。盲审标有歧义或与答案不一致的题仍按原答案计入总分。
- **D 轮**先在等待确认时测试 176 条不同消息，再把其中 96 条撤销消息放到确认后重测，共 272 次。换目标要成功预览并完成新动作。非指令不应产生预览或被识别成撤销。重试旧凭据一律应被拒绝。
- **录制顺序**为 Godot 旧版、Godot 新版、Mono 新版、Mono 旧版。先测首轮，再按同样顺序测中断。八份原始记录齐全后沿用 [G 轮流程](revision07.py)和 [Scene 计分器](scene07.py)复算。`paired` 按同一句统计改对和改错的数量。双侧精确检验只使用这两类变化，p 值未作多重比较校正。
- **查重**覆盖[历史面板](holdout07h/build.py)直到 G 轮和中断 C 轮、两套双语训练集 `scene` 与 `turn_roles`、新面板之间的重复，以及 256 条迁移输入和 275 条命令回归输入。后两者只取第三列文本。历史索引已包含 1,651 条开发指纹，`secondaryDevelopment` 单独列出这部分，去重时取并集。先做 NFKC 规范化和大小写折叠，只保留字母数字，再检查仅替换颜色或方向的句式。`metadata.json` 的行号从 1 开始。`unseen` 剔除两类命中，全集成绩保留。复测的撤销句沿用原句行号。
- **版本核验**从 G 轮汇总追溯源码清单。录制时逐份核对本地 Git 文件和编译产物的摘要。两版共用相同的文件清单、驱动、编译参数和工具链。运行时代码只允许 `ScopedTurns.cs`、`SceneData.cs`、`SceneIntent.cs`、`scene_data.gd` 和 `scene_turns.gd` 有差异。Fit 的 `scene_*.py` 另记摘要。

## Gates / 验收门槛

| Per candidate host / 新版逐端验收 | Required / 要求 |
|---|---|
| Exact first turn / 首轮完全匹配 | ≥ 304/320 (95%), also ≥ 95% on `unseen` when present / 有重复时去重后也须达标 |
| Actions and withdrawals / 动作与撤销 | ≥ 90% (144/160) and ≥ 98% (63/64) |
| Wrong preview, unconfirmed execution, timeout / 错误预览、未确认执行、超时 | 0 each / 各为 0 |
| Explicit cancellation before and after confirmation / 确认前、确认后明确撤销 | ≥ 98% (95/96) in each phase / 两个阶段分别达标 |
| Old ticket accepted, old effect applied / 旧凭据获准、旧动作生效 | 0 each / 各为 0 |
| P95 around Ask, including Godot polling / 判断耗时，Godot 含轮询 | ≤ 1,000 µs separately for H and D / 两轮分别达标 |

`--require-targets` fails if either candidate misses any gate. The 99% mark (317/320), neutral and switch counts are descriptive. P95 excludes startup and full-frame rendering. The hosts are Godot 4.8 headless and Unity 2022.3.62f2c1's bundled Mono SDK.

新版在任一宿主上有一项未达标，`--require-targets` 就返回失败。99%（317/320）、非指令和换目标的成绩只供对照。P95 不含启动与整帧渲染。实测使用 Godot 4.8 无界面模式与 Unity 2022.3.62f2c1 自带的 Mono SDK，未运行 Unity 编辑器或播放器。

## Commands

From the source root, or matching Fit and Benchmarks packages extracted together, use Python 3.11+. Verification needs neither Git nor engines. To verify after source changes, append `--archive` followed by the trusted **Focus** summary SHA-256 to either check. This pins the historical metadata and overlap instead of recomputing them from current sources. The locked panels, G summary and G metadata are still required.

在源码根目录或解压到同一目录的同版 Fit 与 Benchmarks 包中，用 Python 3.11 以上版本复核。无需 Git 和引擎。源码变化后，给任一复核命令追加 `--archive` 和发布时公布的 **Focus** 汇总 SHA-256，沿用历史元数据和查重结果。仍需保留封存题库、G 轮汇总与元数据。

```sh
python benchmarks/focus07.py --check
python benchmarks/focus_chart.py --check
python benchmarks/focus07.py --check --require-targets
```

Only a fresh recording needs Git history and the pinned local tools. The following PowerShell example keeps each run in a new directory. `--dev` uses the older `holdout07d` and small interruption fixtures. It never imports H or interruption D. A later recording cannot replace the first pass.

只有重新录制才需要本地 Git 历史和指定工具链。下面的 PowerShell 示例使用独立新目录。`--dev` 只读取旧版 `holdout07d` 和小型中断样例，不导入 H 轮或中断 D 轮。复测不替换首轮记录。

```powershell
$editor = "C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe"
$engine = ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe"
python benchmarks/focus07.py --dev --editor $editor --engine $engine --out .artifacts/focus-dev
python benchmarks/focus07.py --capture --editor $editor --engine $engine --out .artifacts/focus-repeat --blind benchmarks/results/2026-12-14-focus/blind.json
python benchmarks/focus_chart.py --write --evidence .artifacts/focus-repeat --out .artifacts/focus-repeat.svg
```

`benchmarks/results/2026-12-14-focus/` contains `metadata.json` for source and input hashes, `turns/` and `interruptions/` for raw traces, `blind.json` for the separate review and `summary.json` for paired outcomes and `missedTargets`. `docs/focus.svg` is derived from those verified files.

上述目录中，`metadata.json` 记录源码和输入摘要，`turns/` 与 `interruptions/` 保存逐次记录，`blind.json` 保存独立盲审，`summary.json` 给出配对结果和 `missedTargets`。核验后据此生成 `docs/focus.svg`。
