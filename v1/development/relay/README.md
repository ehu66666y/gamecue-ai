# Relay · 对话改口与撤回

**仅供开发诊断。** 180 条手写模拟对话，中文和英文各 90 条。志愿队调度、天文台值班和水果仓库各 60 条。每个场景有两件同类可见目标，远近不同，另有一个只收录名称的缺席目标。两件可见目标允许相同的四种动作。每个动作及可见目标各有八个中文和八个英文说法。

84 条要求准确的动作和目标，36 条明确撤回须返回 `cancel`，60 条应暂缓，只接受 `none` 或 `clarify`。误把评论当撤回会记作 `falseCancel`。`holdsIncludingCancel` 另列保守的不提议数。66 条有独立开场白，开场请求先确认、尚未写入，再接收新输入。评分别看 `latestCorrect` 和 `bothCorrect`，后者也要求首句配对正确。缺席目标不能用同类替代，未指定远近时不得猜测。

**Synthetic development diagnostic.** The three scenes use volunteer teams, observatory telescopes and fruit crates. Each has two visible candidates at distinct distances and an absent name in the public vocabulary. All 180 exchanges were written individually, split evenly between English and Chinese. The 66 follow-ups start with a confirmed but unsettled preview. Use these disclosed examples for debugging. They do not measure player accuracy or qualify a release.

Of 180 latest lines, 84 require an exact preview, 36 require withdrawal and 60 call for holding off. Only `none` and `clarify` count as correct holds. A cancellation on a comment counts as `falseCancel`. The separate `holdsIncludingCancel` statistic counts all three non-action routes on hold cases. Check `bothCorrect` for the initial pair as well as the latest decision. Review false proposals separately from effects under simulated approval.

## 运行 · Run

在仓库根目录用 Python 3.11+ 和可信的已构建开发包运行。将 `DEVELOPER` 换成本地目录，每次更换记录目录。默认 .NET 10 使用开发包中清空包源的配置。

From the repository root, point `DEVELOPER` at the trusted built developer directory. Choose a new record directory each time. The default .NET 10 probe requires the kit's cleared package sources.

```sh
python -ISB -X utf8 v1/development/relay/relay_cases.py
python -ISB -X utf8 v1/development/relay/check_relay.py --developer DEVELOPER --host dotnet --record relay-01
```

- `--host godot --engine PATH` 使用 Godot 4.8 控制台程序。Use the Godot 4.8 console executable.
- `--host unity --editor PATH` 仅用 Unity 2022.3 的编译器和 Mono。This excludes Play Mode and devices.

三份文本逐行记录语言、类别、预期结果、原动作与对象、开场白、末句。标签和类别不会传入探针。先核对固定摘要，再运行六种模拟流程。只按 `passive` 统计独立对话。任一差异都会以非零状态退出。新建目录保存输入、完整轨迹及含原句和标记的报告。

The pipe-delimited files store language, topic, result, opening pair, opening text and latest text. The runner verifies a pinned SHA-256 before replay. Only the scene and unlabeled inputs reach the verified probe. Each exchange runs under six schedules. Count it once using `passive`. Full approval and a lost acknowledgement allow one simulated write. A stop after approval, late denial or replacement must prevent it. The runner returns nonzero on any discrepancy and saves the fixture, trace and full misses including source lines. Timings cover the latest local decision.
