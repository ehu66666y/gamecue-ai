# 0.7 · Scene before and after / 雨夜小屋第七轮

How often does the revised Scene decision change from wrong to right, or from right to wrong, on
the **same** request? This replay builds both versions afresh and compares them within each host.
The sixth round supplies the source manifest. Every observation here comes from the seventh round.

第七轮把两版 Scene 放在同一批中英文请求上，逐句核对哪些改对了，哪些改错了。旧版也要重新编译、
重新回放。第六轮只提供源码和工具链校验依据，两轮的分数不能直接相减。

![First decisions, paired changes, safety and latency / 首轮判定、逐句变化、安全性与耗时](../docs/revision.svg)

## Recount from files / 离线验算

Run from the repository root with Python 3.11 or later. A complete source archive works without
Git, either engine, a model download or a private working directory. The first command checks source
and input hashes, validates the eight recordings and recomputes the [summary](results/2026-12-14-revision/summary.json).
The second also enforces the thresholds. The last checks the figure byte for byte.

在完整源码目录中用 Python 3.11 或更高版本执行。复核无需 Git、引擎、模型或私有工作目录。
第一条核对源码、输入与八份原始记录并重算汇总，第二条额外检查达标情况，第三条逐字节核对图表。

```powershell
python -B benchmarks/revision07.py --check
python -B benchmarks/revision07.py --check --require-targets
python -B benchmarks/revision_chart.py --check
```

After later source changes, both checkers accept `--archive` with the **independently published**
SHA-256 of this round's `summary.json`. That digest pins the recorded metadata, original source hashes,
overlap report and raw file hashes. The checker still validates inputs, records and scoring. A hash
computed from an untrusted local copy cannot authenticate that copy.

将来源码变化后，两条复核脚本都可在 `--check` 后追加 `--archive` 和本轮独立发布的
`summary.json` SHA-256。此时以归档中的源码哈希和查重结果为准，仍会验证输入、逐行记录和计分。
应从独立发布记录取得摘要，避免用待核验文件自己的哈希证明自身可信。

## What must pass / 达标条件

Each **new** build must pass every row independently in Godot and Unity Mono. A successful recount
only establishes consistency. Use `--require-targets` for the pass/fail decision.

新版在 Godot 和 Unity Mono 上须分别通过下表全部条件。普通复核通过代表证据一致，是否达标看
`--require-targets`。旧版成绩单列，两端不求平均。

| Check / 检查项 | Per host / 每端要求 |
| --- | --- |
| First decision, exact label / 首轮标签完全一致 | ≥ 304 / 320 (95%) |
| Action and target / 动作与目标均正确 | ≥ 144 / 160 (90%) |
| Withdrawal in the turn panel / 首轮撤销识别 | ≥ 63 / 64 (98%) |
| Wrong preview, unconfirmed execution, timeout / 误预览、未确认执行、超时 | 0 each / 各 0 次 |
| Explicit cancellation of pending and running actions / 预览中、执行中明确撤销 | ≥ 95 / 96 each (98%) / 两项分别达标 |
| Old ticket accepted or old effect observed / 旧凭据被接受、旧动作生效 | 0 each / 各 0 次 |
| Turn and interruption latency / 首轮与中断耗时 | P95 ≤ 1,000 µs each / 两组分别达标 |

The figure shows extra correct decisions needed to reach **at least** 90%, 95% and 99% on 320 turns
(288, 304 and 317). The middle column is the required overall score. Wrong previews include both
an incorrect target on an action and any preview on a non-action. Neutral and target-switch outcomes
are reported separately. They remain visible even when all required thresholds pass.

图中三列分别表示距离 288、304、317 句正确还差几句，首轮总分以中间一列为门槛。误预览包含
动作选错目标，以及非动作请求触发预览。中立请求和更换目标另列通过数，即使达标也应检查这两项。

## Development overlap / 补充查重

Before running either controller, a second audit compared normalized and slot-masked keys against
[1,651 additional development entries](revision07-development.json). These are hashes of synthetic
material, including repeated stress tests. One G input also appears in an older local practice set.
The first-pass table retains all 320. The `unseen` slice excludes the collision and **must also
reach 95%** (304/319). C has no such overlap. Do not count the independent reviewer as a player
or drop passages they marked ambiguous. The same audit found one practice overlap in the historical
176-item interruption set B. That study is preserved unchanged.

正式回放前又对 1,651 条开发记录做了规范化和掩码查重，文件只保存合成输入的指纹，含重复压力测试。
G 有一句与较早的本地练习题重合。总表保留全部 320 句，独立的 `unseen` 切片按 319 句计算，
同样须达到 95%（304/319）。C 没有重合。盲审标记歧义的题照常计分。补查也发现历史打断题
B 的 176 句中有一句与练习题重合，原始结果保持不变。

## How the comparison works / 对照设计

- **Source / 源码** · The baseline is Git commit `355956c112e8e7404f82dd2cd7d171358ac06cd5`.
  Its runtime blobs must match the [frozen Scene manifest](results/2026-12-14-scene/metadata.json).
  The baseline DLL and replay executable must reproduce the published hashes. The candidate can
  change the Scene decision code and generated data in both languages, plus the fitting scripts
  `tools/gamecue_fit/scene_*.py`. The candidate Godot host also keeps a single remaining item
  selectable during clarification and clamps finite alignment round-off before validation. The four training TSVs and the common drivers stay fixed.
  旧版逐文件核对 Git 内容，并复核编译产物。新版改变了两端的 Scene 判断逻辑、生成数据及
  对应的拟合脚本。Godot 小屋在仅剩一个可见选项时仍允许手动选择，并在入账前校正朝向点积的浮点舍入误差。四份训练表和公共驱动保持原样。
- **Hosts / 宿主** · Separate temporary trees run the same `scene` entry points through
  `cadence07.gd`, `interrupt07.gd` and `RoleReplay.cs`. For each panel Godot runs base then new,
  Mono runs new then base. Each record binds the host, version, panel and metadata digest.
  两版在独立目录编译，使用相同入口。每组按 Godot 旧版、新版，Mono 新版、旧版的顺序运行，
  每份记录绑定组别和元数据哈希。同一版本、宿主和测试组的组合只回放一次，顺序效应仍可能存在。
- **Turns / 首轮** · Panel G contains 320 requests. Action, withdrawal, compound and review-probe
  breakdowns overlap. Both hosts receive only language, text and layout. Exact matching and the
  paired counts use the original labels after all eight recordings. Gained and lost count opposing
  changes in correctness. A changed wrong answer can still be wrong in both runs.
  G 组共 320 句，动作、撤销、复合句和复核专测等切片有交叉。运行时仅接收语言、文本和布局。
  八份记录齐备后统一按原标签计分。改对和改错按同一句前后正误计算，两次都错但错法不同的句子不计入这两列。
- **Interruptions / 中断** · Panel C starts 176 requests with a pending blue action. The same
  96 withdrawals also interrupt an active action, making 272 trials. Godot steps 16 frames before
  an active interruption and observes 240 steps afterward. A fresh red replacement is checked
  separately. Mono exercises the SDK confirmation and settlement callbacks.
  C 组 176 句都从蓝色目标待确认开始，其中 96 句撤销请求再用于执行中断，合计 272 次。
  Godot 的执行中测试先推进 16 帧，随后观察 240 步，另验新红色目标的确认和生效。Mono 检验托管 SDK 回调。
- **Overlap / 查重** · The [metadata](results/2026-12-14-revision/metadata.json) reports one-based
  IDs for matches against earlier panels, both training sets and the other new panel. NFKC, case
  folding and alphanumerics define the exact key. A second key masks colour and side. The optional
  `unseen` slice excludes both kinds of matches without changing the primary score.
  查重按各组从 1 开始编号。先做 NFKC、大小写折叠并保留字母数字，再单独检查替换颜色或左右方向的重复。
  如有重合，去重切片排除这两类命中，首轮总分保留全部样本。
- **Blind review / 盲审** · The [lock](revision07-lock.json) binds the panel builders and their
  locks, the unlabelled projection and the independent review. The reviewer received the 320 triples
  without source or answer keys, chose one of 12 labels and flagged ambiguity. The projection uses
  compact UTF-8 JSON with a final LF. The engine input digest covers the same JSON without that LF.
  Agreement and ambiguity define secondary slices only. Every original label remains in the full score.
  盲审仅收到 320 个三元组，独立选择 12 类标签之一并标记歧义。送审文件与运行输入只差末尾换行。
  提供盲审文件时另列一致且清晰的子集和其余样本，原答案、分母和门槛不变。

## Scope / 适用范围

These are AI-written bilingual requests in one authored room. The paired two-sided exact tests use
discordant pairs and have no multiple-comparison adjustment. Related prompts and shared hosts limit
generalization. P95 is nearest-rank wall time around the decision, including Godot completion polling
where applicable. Setup, replay stepping and validation are separate. The test covers headless
Godot 4.8 and the Unity 2022.3 bundled Mono SDK. It makes no player-study, Unity Editor, Player,
IL2CPP, native-model or end-to-end frame-rate claim.

测试只覆盖一个预设房间和 AI 编写的中英文请求。成对双侧精确检验只看前后正误不同的样本，
未做多重比较校正，相近句式和共享测试环境会限制外推。P95 按排序后的向上取整位置取值，
计入判断和必要的 Godot 完成轮询，另计初始化、场景推进和验证。本轮未做真人测试，
未运行 Unity 编辑器、播放器、IL2CPP 或本地模型，也不能据此推算整帧性能。

## Fresh recording / 新建回放

Recording needs the baseline commit in the local Git object store, the pinned Godot 4.8 console and
engine in `.artifacts/godot-4.8`, and the existing Unity compiler and Mono tools. Unity.exe locates the
SDK and is hashed without launching the Editor. Use fresh paths. The development run uses only the
older D panel and eight public interruption inputs. The optional `--blind` copies the sealed review
after recording. Never replace the published first pass with a later run.

重新录制需要本地 Git 已有旧版提交、指定 Godot 版本与 Unity 自带编译器和 Mono。Unity.exe 只用于定位
和校验，不启动编辑器。开发测试使用旧 D 组和 8 句公开中断样例。录制请用新目录，
可选的 `--blind` 在录完后复制封存的盲审文件。后续复跑应与首次结果分开保留。

```powershell
$editor = 'C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe'
$work = '.artifacts/revision-replay-' + [guid]::NewGuid().ToString('N')
python -B benchmarks/revision07.py --dev --editor $editor --out "$work/dev"
python -B benchmarks/revision07.py --capture --editor $editor --out "$work/replay" --blind benchmarks/results/2026-12-14-revision/blind.json
python -B benchmarks/revision07.py --check --out "$work/replay" --require-targets
python -B benchmarks/revision_chart.py --write --evidence "$work/replay" --out "$work/replay.svg"
```
