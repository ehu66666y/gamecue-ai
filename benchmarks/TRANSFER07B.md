# Transfer 0.7B · Same requests, two readers / 新旧版本同题对照

[Paired figure](../docs/transfer-b.svg) ·
[Results and changed rows](results/2026-12-14-transfer-b/summary.json) ·
[Source and environment hashes](results/2026-12-14-transfer-b/metadata.json) ·
[Scoring rules](TRANSFER07.md)

**Both readers answer panel B.** A on the figure means the original reader from
commit `9eaf6c9190c2cd60be88d0cb9d03db5fe3f238db`. B means the revision.
The comparison holds the host and the request fixed. The earlier panel's
accuracy never enters the calculation.

图中的 A 和 B 分别代表旧版和修订版。两版都处理第二组的全部 256 条请求，按同一运行环境、
同一行题目配对。旧版答错而修订版答对计入“新增”，反过来计入“退步”。即使总分相同，
也能看出哪些题变好了、哪些题变差了。行号从 1 开始，可直接在各自的原始回放文件中核对。

四个新场景均为人工构造，每个场景各有 32 条中文和 32 条英文请求。游戏会声明动作、
对象别名和允许的交互。本测试覆盖这批词表和场景下的指令识别。真实玩家、第三方游戏、
口语输入、跨回合记忆、确认与结算都超出测试范围。

## What was held fixed

The second authored panel supplies four new synthetic worlds and 256 written
requests. The same [strata and quotas](TRANSFER07.md#read-the-evidence) give
144 actions, 112 other requests, 32 cancellations and 128 turns with a supplied
offer. Both readers use the same two drivers, world definitions and file order.
Each world declares its own vocabulary, aliases, item permissions and locations.
The readers receive only those definitions and stripped
`[world_id, language, text, offered_verb]` tuples.

The audit requires distinct world IDs across panels. It normalizes prompts with
NFKC, case-folds them and keeps only alphanumeric characters. Any shared key
between B and panel A, or between B and the command regression file, rejects the
run. The command file uses the third pipe-delimited field and skips blank and
comment lines. The earlier requests are used only to build overlap keys.
This detects normalized repeats. Paraphrases and shared linguistic templates
can remain.

The original summary is pinned at
`0c46b7ff30832b93bfe57e0f38a8acc6e2e2bb1cdebd311b51d46947acfa8e2d`.
It binds the original metadata, which binds 26 C# and four GDScript files.
At capture time `git cat-file --batch` reads those blobs directly from the
original commit. Each SHA-256 must match. The candidate uses the same manifest.
Changes are allowed only in `CommandLanguage.cs`, `LiveCommands.cs`,
`command_language.gd`, `live_commands.gd`, `SceneData.cs` and `SceneIntent.cs`.
The last two can contain independent scene work. Inspect `changedSources`
for the actual differences. This is a comparison of reader revisions as
packaged, with no attribution of gains to a single code change.

## Reading the results

`baseline` and `candidate` each contain the full per-host tables and paired
Godot versus Unity decisions. `changes.godot` and `changes.unity` compare
the two readers **within** a host.

- `gainedRows` lists incorrect-to-correct turns. `lostRows` lists
  correct-to-incorrect turns. `bothWrongRows` includes turns both readers
  missed, even if they failed differently. `changedDecisionRows` compares
  route, verb, target and confirmation state independently of correctness.
- `deltaPoints` equals `100 × (gained − lost) / n` for each set of paired
  requests. Changes are broken out by world, language,
  world and language together, request group, offer and expected route.
  The chart shows absolute counts alongside bars scaled to each row's size.
- `falseAction`, `wrongAction`, `wrongTarget` and `missedAction` include
  introduced and resolved row lists. A missing preview differs from an
  incorrect preview. Non-action responses must contain no action payload.
- `--require-targets` applies to the candidate on each host. It requires
  at least 95% exact decisions and 95% action recall, every cancellation,
  zero false actions on non-actions, zero wrong action attempts on actions
  and a p95 Ask duration of at most 1 ms. Both readers' misses remain visible.
  Passing these thresholds does not imply that every prior success was retained.

The 256 requests occur once in each of four processes, in fixed order across
readers and hosts. There is no warm-up, retest or best-run selection. Setup,
first-call and nearest-rank timing follow the [original protocol](TRANSFER07.md).
The first call remains in the percentiles. Process order, scheduling and caches
can affect these local measurements. The 95% Wilson limits describe individual
rates on this grouped sample. The four runs share requests. They do not provide
1,024 independent language observations or a population estimate for other games.
Only preview decisions are exercised. Neither driver invokes confirmation or
settlement.

## Verify offline / 离线复核

From a source tree or unpacked kit with Python 3.10+ and its standard library,
run either command. No engine, Git or network access is needed for verification.

```sh
python benchmarks/transfer_revision.py --check
python benchmarks/transfer_revision.py --check --require-targets
```

Verification checks the seals, redoes the overlap audit and matches every raw
row to its case and one-based tick. It reconstructs all scores, paired changes
and the SVG. Normal verification checks the current candidate sources. After a
later runtime change, add `--archive` followed by the trusted lowercase SHA-256
of the published **B** summary to `--check`. This skips only the live candidate
source comparison. The pinned A summary and metadata, original audit inputs,
drivers, runner files, chart and raw evidence remain mandatory. Retain the
published B digest separately from the downloaded evidence.

## Capture / 采集

Recording requires a trusted, frozen `transfer07b-protocol.json` with
`version` equal to `0.7B`. Its `sha256` object binds `build.py`, `lock.json`
and `godot/tests/command_cases.txt`. The B lock also binds the worlds, cases
and dataset documentation. Use a fresh source copy containing the original
commit and no existing B outputs. Both the output directory and chart are
exclusive. An incomplete run leaves its directory in place.

```powershell
python benchmarks/transfer_revision.py --capture --editor 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe' --engine '.artifacts\godot-4.8\Godot_v4.8-stable_win64_console.exe'
```

This uses headless Godot 4.8 and the Unity installation's Roslyn compiler
and Mono runtime. It opens no Unity editor. Both isolated builds finish
before the first replay. Both readers finish before scoring begins.
The study writes `docs/transfer-b.svg` and
`benchmarks/results/2026-12-14-transfer-b/`. The latter contains a shared
`input.json`, `metadata.json`, `summary.json` and separate `godot.json`
and `unity.json` files under `baseline/` and `candidate/`.

For an isolated smoke test, `--dev` reads private mocks under
`.artifacts/transfer-harness/revision-toy/`. It expects `worlds.json`,
`cases.json`, `control-cases.json`, `command_cases.txt` and separate
`baseline/` and `candidate/` mock source trees with the runtime paths above.
Development never reads the published panels or extracts Git objects.
Use `--check --out` with the printed scratch directory to verify a private run.
