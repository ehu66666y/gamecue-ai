# Transfer 0.7C · Launch vocabulary / 发布候选版指令识别

[Bilingual comparison](../docs/transfer-c.svg) ·
[Paired outcomes](results/2026-12-14-transfer-c/summary.json) ·
[Source and tool hashes](results/2026-12-14-transfer-c/metadata.json) ·
[Scoring definitions](TRANSFER07.md) · [Paired protocol](TRANSFER07B.md)

Both readers receive the same 256 new requests in **panel C**. B in the
figure identifies the reader from commit `1016c43bb5477c9649b310fcc062f4208ecf2c17`.
C identifies the launch candidate. The comparison pairs the two decisions for
each request on the same runtime. Previous panel scores do not enter the result.

图中的 B 和 C 是两个版本，两版都答第三组题。四个新场景各有 32 条中文和 32 条英文
请求。每条请求只回放一次，按运行环境和题号配对。旧版答错、新版答对算新增，反过来算
退步。图中两侧的条长分别表示新增和退步占该行题数的比例。

结果文件中的 `omitWorldDeltaPoints` 每次排除一个场景，重新计算剩余 192 题的命中率
差值。如果排除某个场景后提升消失，就能看出这批题上的进步对该场景有多依赖。
四次差值的最小值和最大值只描述这种敏感性。真实玩家和第三方游戏仍需单独实测。

## Fixed design

- Four independently authored synthetic catalogs use the same quotas as panel A.
  The 256 requests include 144 expected actions and 112 other turns, including
  32 cancellations. Each world declares its verbs, aliases, objects, permissions
  and spatial relations. An offered action is explicit per-turn context.
- The audit rejects any C world ID shared with A or B. It requires unique C
  prompts and zero overlap with either earlier panel or the command tests
  after NFKC normalization, case folding and retaining alphanumeric characters.
  This excludes normalized duplicates. Similar meanings or templates can remain.
  Neither host receives prior prompts, reference answers or group labels.
- The trusted `transfer07c-protocol.json` uses version `0.7C`. Its `sha256`
  object binds `build.py`, `lock.json` and `godot/tests/command_cases.txt`.
  The C lock binds the four dataset files. B's published summary digest is
  `934608b30f5ce49b3d9a9b8bd412597f24b057026f8134fb32e5d80ab8493537`.
  Its metadata supplies the B source hashes, the B protocol seal and both
  earlier prompt-file hashes.
- The original paired harness extracts the B blobs without checking out a
  branch. Its source allowlist, isolated builds, two drivers, file order and
  single pass per reader and runtime stay fixed. Both builds finish before
  replay. All four processes finish before scoring. Each turn invalidates the
  previous preview. Only Ask is timed. No confirmation or settlement is attempted.

## Interpretation

For each runtime, `changes` gives one-based `gainedRows`, `lostRows` and
`bothWrongRows` along with introduced and resolved errors. `all.deltaPoints`
equals `100 × (gained − lost) / 256`. `sensitivityRangePoints` spans the four
leave-one-world-out differences. It describes dependence on these specific
catalogs. The separate Wilson 95% limits describe each measured rate. Requests
share vocabularies and scenarios, so neither quantity estimates performance on
arbitrary games. Timings come from one local pass and include the first call.

The launch candidate must meet **all** thresholds separately on both hosts
when `--require-targets` is set. Exact decisions and active recall must each
reach 95%, every cancellation must be correct, false and wrong action attempts
must both be zero, and p95 Ask time must be at most 1 ms. A failed threshold
remains visible in the evidence. A positive net change can coexist with losses.

## Offline verification / 离线复核

Use Python 3.10+ from the source tree or the unpacked kit. No engines, network
or Git are needed to reconstruct the scores, paired changes and figure.

```sh
python benchmarks/transfer_launch.py --check
python benchmarks/transfer_launch.py --check --require-targets
```

Normal verification checks the current candidate sources. To verify historical
results after later runtime changes, add `--archive` followed by the separately
trusted lowercase SHA-256 of **C's** `summary.json`. The earlier protocols,
reference prompt files, B metadata and summary, original runners, drivers,
C data and raw results must still match.

## Capture / 采集

Recording requires the pinned commit locally and the same Windows tools as
panel B. Use a fresh source copy with no previous C outputs. This command
reserves `benchmarks/results/2026-12-14-transfer-c/` and writes
`docs/transfer-c.svg`. Existing evidence cannot be overwritten.

```powershell
python benchmarks/transfer_launch.py --capture --editor 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe' --engine '.artifacts\godot-4.8\Godot_v4.8-stable_win64_console.exe'
```

Private `--dev` smoke runs use `.artifacts/transfer-harness/launch-toy/`.
The mock layout follows panel B with separate `control-a.json` and
`control-b.json` files in place of the single earlier reference.
