# GameCue 0.7 · Cross-game commands / 跨游戏指令识别

[Bilingual figure](../docs/transfer.svg) ·
[Per-host results](results/2026-12-14-transfer/summary.json) ·
[Capture metadata](results/2026-12-14-transfer/metadata.json) ·
[Data audit](transfer07/build.py)

How often does the same command recognizer return the right decision after a game
supplies a different set of verbs, aliases, allowed interactions and positions?
Both hosts see all 256 written requests, once each, in the same order. Each request
has a paired result. There are 256 observations of language, not 512 independent ones.

这个测试用四个独立编写的合成游戏场景，检查同一套指令识别逻辑能否适应不同的动作、
别名、可交互对象和空间关系。每个场景各有 32 条中文和 32 条英文请求。两个运行环境
分别按原顺序处理全部 256 条请求。动作、对象和可确认状态必须同时正确。取消、澄清和
普通陈述也必须走对分支，且不能夹带动作。误触发、选错对象、漏选以及两端不一致的
行号都可以从结果文件追查。

数据来自人工构造的留出题。游戏会提供允许的动作和别名。结果只覆盖这些词表与场景，
无法据此推算真实玩家在任意第三方游戏中的成功率。这里只测到生成预览为止，未调用
确认或结算，也未测游戏内的移动、动画、存档、语音输入和多人同步。

## Read the evidence

The four synthetic worlds are an authored holdout. The public schema specifies the
strata and vocabulary contract. The test measures transfer to new configurations
with the supplied aliases. It gives no population estimate for players, unlisted
verbs or third-party games. Each case starts with an independent turn. A supplied
offer is explicit context, not a prediction from an earlier case.

| Stratum per world and language | Expected route | Cases | With offer |
| --- | --- | ---: | ---: |
| Named verb and object / 明示动作与目标 | preview | 8 | 0 |
| Use the offered verb / 承接提议 | preview | 3 | 3 |
| Spatial reference / 空间指代 | preview | 4 | 2 |
| Correction / 改口 | preview | 3 | 2 |
| Cancellation / 取消 | cancel | 4 | 4 |
| Report / 陈述 | none | 4 | 2 |
| Ambiguity / 需澄清 | clarify | 3 | 2 |
| Aside / 旁白 | none | 3 | 1 |

There are 144 requested actions, 112 other turns and 128 turns with an offer.
Inspect `group.named.activeRecall` for the 64 explicit, named requests. The figure
and `group` table show the 24 offered, 32 spatial and 24 correction cases separately.
The `offer` table includes **all** turns with and without an offer, even cancellations.

Each host in `summary.json` has `all`, `world`, `language`, `worldLanguage`, `group`,
`offer` and `route` tables. Rates carry hits, denominator, percentage and two-sided
95% Wilson score limits in percent. A zero denominator yields a null estimate.
These intervals are descriptive. Requests share vocabulary and scenarios, so
their independence and representativeness are limited.

- **Exact** requires the reference route. A preview must also match the exact
  verb and target and have both a token and permission to confirm. The Godot
  driver uses token presence when no separate confirmation flag is exposed.
  The other three routes must have empty verb and target, no token and no
  confirmation permission. Human-readable reasons are compared separately.
- **Active recall** divides exact previews by requested actions. **Action
  precision** divides exact previews by attempted actions. The latter include
  every preview and any other response leaking an action field or permission.
- **False action** counts attempts on non-action turns. **Wrong action** counts
  incorrect attempts on action turns, including incomplete previews. Abstentions
  on these turns count as missed actions. Wrong verb, wrong nonempty target and
  missing target are separate diagnostics and may overlap other errors.
- **Cancellation recall** requires a clean cancellation on every expected
  cancellation. This checks recognition only. Neither driver calls `Confirm`
  or `Settle`, so no inference about completed effects or rollback follows.
- `issueRows` and `paired` use one-based file positions. Agreement compares
  route, verb, target, token presence and confirmation permission. The paired
  table distinguishes both correct, both wrong and correct on one host only.
  `targetCounts` shows requested, selected, correct and missed references by
  object ID. Repeated selections include valid repeats. Excess selections count
  choices beyond the number of requests for that ID.

With `--require-targets`, **each host** must reach at least 95% exact decisions
and 95% active recall, recognize every cancellation, make zero false or wrong
action attempts and keep p95 Ask time at or below 1 ms. A capture that misses
a target remains available for inspection. Ordinary verification checks evidence
integrity and reports all misses.

## Verify offline / 离线复核

From the source tree or the unpacked kit, use Python 3.10+ with its standard
library. Verification needs no engines, Git checkout, network or package install.

```sh
python benchmarks/transfer_eval.py --check
python benchmarks/transfer_eval.py --check --require-targets
```

The verifier audits the sealed data and reconstructs the exact engine input. It
checks the hashes of the four GDScript files, 26 C# sources, both drivers and
both benchmark scripts. The metadata also records the environment, tools,
compiler references and output binary hashes. Offline verification validates
the recorded provenance and recalculates the results from the raw rows. It
does not reproduce timing measurements or rehash an installed engine.

The SHA-256 of `summary.json` binds the raw host outputs, input and metadata.
Keep the published digest separately. To check historical evidence after
changing the runtime, append `--archive` and the trusted 64-character lowercase
summary digest to `--check`. This permits runtime source drift only. It still
requires the original runner, drivers, data, metadata, raw bytes, recalculated
summary and figure. A digest calculated from the same untrusted download provides
no independent authentication.

## Record a fresh study / 重新采集

Use a clean copy with the output directory and figure absent. Preserve any prior
evidence separately. Recording uses the pinned Windows Godot 4.8 stable console
build and Unity 2022.3.62f2c1's bundled Roslyn, .NET Standard 2.1 and Mono.
Godot runs headless. Unity runs the managed package with no editor or scene open.
The default Godot executable lives in `.artifacts/godot-4.8/`. Supply `--engine`
to select that same build elsewhere.

```powershell
python benchmarks/transfer_eval.py --capture --editor 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe'
```

For a smoke test use `--dev` instead, with private `worlds.json` and `cases.json`
in `.artifacts/transfer-harness/toy/` following the same field layout. Development
runs stay in scratch. Use `--check --out` with the printed development directory
to verify one. The dev path never loads the holdout.

Recording reserves `benchmarks/results/2026-12-14-transfer/` before asking the
first question. An interrupted run leaves its directory in place. No retries,
best-of selection or warm-up passes occur. Each isolated host receives only
the world definitions and ordered `[world_id, language, text, offered_verb]`
tuples from `input.json`. Labels and groups stay with the scorer. Both processes
echo the stripped tuple and increasing tick, making missing, duplicate,
reordered or relabelled rows detectable. Raw files contain token presence only.

`setupUs` covers creating all sessions, configurations and frames after JSON
parsing. One process per host reuses one session per world. Each driver
invalidates the previous preview before each turn. The clock surrounds only
`Ask` or `ask`. It excludes invalidation, loading, serialization and display.
`askUs` reports the first call and nearest-rank p50, p95, p99 and maximum in
microseconds, including the first call. Group first times refer to the first
matching row in the shared run. The raw files retain ticks and clock frequency.
These are local command timings, with no measure of rendering or end-to-end
game latency.
