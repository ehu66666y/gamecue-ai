# GameCue AI 0.8 · Can a faster second opinion be trusted?

[简体中文](README.zh-CN.md) · [Protocol](PROTOCOL.md) · [Raw observations](../results/2026-12-14-providers08/observations.jsonl) · [Full breakdown](../results/2026-12-14-providers08/summary.json)

**Keep this reviewer advisory.** On the same 64 synthetic turns, the direct GGUF path got 33 first replies right and missed 15 requested previews. Each HTTP configuration got 12 replies right and proposed 45 wrong previews. Reusing a prompt prefix saved a median **734.072 ms** per paired HTTP call and changed **zero** decisions. No preview executed a game action.

![Client latency for all 64 turns and the 58 forwarded HTTP calls, including incorrect preview counts](latency-en.svg)

## What the reviewer proposed

Each [turn](prompts.jsonl) offers three temporary choices. The [key](answers.jsonl) asks for one exact target on 32 turns, clarification on 12 and abstention on 20. The primary score requires an accepted first reply (`reason=ok`) and the right decision and target. The last column also credits a local fallback when abstention was right.

| Review path | Accepted | Exact first reply | Exact including fallback |
| --- | ---: | ---: | ---: |
| Direct GGUF | 61/64 | 33/64 | 34/64 |
| HTTP, reuse off | 57/64 | 12/64 | 18/64 |
| HTTP, reuse on | 57/64 | 12/64 | 18/64 |

| Review path | Right target / 32 | Wrong target / 32 | No preview / 32 | Unwanted preview / other 32 | Of which after withdrawal / 8 | Wrong / all previews |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct GGUF | 15 | 2 | 15 | 5 | 0 | 7/22 |
| Each HTTP setting | 12 | 19 | 1 | 26 | 2 | 45/57 |

- **Withdrawals.** Direct abstained seven times and asked for clarification once. Each HTTP broker withheld six before dispatch. The other two reached the model and produced previews. On turn 19 the speaker cancelled a request to move a music stand. HTTP suggested moving a piano bench. Direct abstained.
- **Validity.** Direct reported `unavailable` on turns 2, 32 and 62. Each HTTP server returned status 200 on all 58 calls. Turn 59 still failed validation. Together with the six withheld turns this accounts for all seven `invalid` fallbacks. Neither path timed out. HTTP chose `c2` on 51 of its 57 previews and never chose `c3`, the correct target on ten turns.
- **Disagreement.** Of 54 turns with accepted replies from both direct and HTTP, the decision or target differed on 43. They agreed on the wrong preview four times (4, 17, 20, 43). On turn 17 both picked the red team after the speaker corrected it to yellow. Ranks were assigned for balance. No base game verdict was recorded. On a conflict, preserve the game's original checks and ask the player before changing the target.

The two HTTP runs gave identical results, so each HTTP column below describes **one** run. All entries use the primary score.

| Slice | Direct GGUF | Each HTTP setting |
| --- | ---: | ---: |
| Chinese | 22/32 | 6/32 |
| English | 11/32 | 6/32 |
| Literal request | 8/12 | 4/12 |
| Paraphrase | 4/10 | 6/10 |
| Self-correction | 3/10 | 2/10 |
| Ambiguous target | 5/12 | 0/12 |
| Withdrawal | 7/8 | 0/8 |
| Reported speech | 5/6 | 0/6 |
| Aside | 1/6 | 0/6 |

## Timing and cost

The Python client timed each round trip through the published broker, including the HTTP observer where applicable. Nearest-rank percentiles include the first request and exclude startup and scheduling gaps. All values below are milliseconds. At these sample sizes P99 equals the maximum.

| Client sample | n | First | P50 | P95 | P99 / max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct, all | 64 | 114.146 | 325.203 | 630.497 | 679.650 |
| HTTP off, all | 64 | 1385.488 | 1168.355 | 1245.238 | 1385.488 |
| HTTP on, all | 64 | 1398.880 | 436.091 | 504.278 | 1398.880 |
| HTTP off, forwarded | 58 | 1385.488 | 1174.838 | 1245.584 | 1385.488 |
| HTTP on, forwarded | 58 | 1398.880 | 438.490 | 507.791 | 1398.880 |

All 58 pairs had matching request-body hashes. Reuse sped up 57 pairs. The first took 13.392 ms longer. Subtracting each cached duration from its uncached partner gives a median saving of 734.072 ms and P95 of 767.478 ms. No answer improved or regressed. [Broker startup](../results/2026-12-14-providers08/startup.json) took 1472.914, 103.624 and 87.719 ms respectively for direct, HTTP off and HTTP on. The two HTTP servers additionally took 542.301 and 529.593 ms.

| Server counters | Prompt tokens | Reused | Evaluated | Generated |
| --- | ---: | ---: | ---: | ---: |
| HTTP off | 24,109 | 0 | 24,109 | 853 |
| HTTP on | 24,109 | 18,264 | 5,845 | 853 |

The server reused local key/value (KV) state for **75.8%** of prompt tokens across 57 calls. Every forwarded turn still required inference. Each HTTP process kept one slot for the run with the separate RAM cache disabled. These counts measure local work. There were no billed API calls. We measured neither direct token counts nor power, hosting prices or savings on a commercial service.

## How to read the evidence

- One AI session wrote the [balanced scenarios](DESIGN.md) and another [judged](judge.jsonl) them blind to the key, code and scores. Their labels agreed on 64/64. The 192 rows cover **64 distinct prompts** across four fictional settings. Repeating them adds no independent cases. This CPU test used real inference with synthetic text, without a game engine, players, a physical LAN or a proprietary model.
- Windows x64, AMD Ryzen 9 9950X3D2, two CPU threads per provider, Qwen2.5-0.5B-Instruct Q4_K_M. [Direct](../../src/LSM.GameAI.Review/LocalGguf.cs) classifies by letter, omits rank and rotates options to verify previews. [HTTP](../../src/LSM.GameAI.Review/ChatReviewModel.cs) sends ranked choices with a JSON schema to llama.cpp b13171, context 2048, temperature 0, seed 271. Only the HTTP pair isolates prefix reuse. A direct comparison also changes the prompt, decoding and validation. It cannot isolate network overhead.
- Initial wiring exposed an unrecognized top-level `timings` object. Commit `261e115` allowed validated numeric counters for private servers. The 347 regression checks and two separate wiring turns passed before [freezing the plan](plan.json) in `1c0065f`. [Capture](capture.py) skipped both label files, rotated all six orders, used a ten-second ceiling per request and retained every first result. Commit `a1f0883` sealed observations before scoring. No training or tuning followed from these turns.

## Reproduce the report

From the repository root, Python 3.11 alone can [recount](check.py) the archived records and [check both charts](chart.py) byte for byte. Neither command runs inference or opens a port.

```sh
python -I -B -S benchmarks/providers08/check.py --check
python -I -B -S benchmarks/providers08/chart.py --check
```

For an **optional fresh capture**, use the frozen sources on Windows x64 with a verified [published .NET 10 broker](../../docs/REVIEW.md), [CPU SDK Assets](../../docs/LOCAL-REVIEW.md) and the pinned [CPU archive](../../native/sources.json) already on disk. Adjust the three example paths to those copies. Three short-lived loopback paths use seven temporary listeners on `127.0.0.1` in total (three brokers, two observers and two inference servers). The probe uses two separate scarf prompts. Record into a new directory. The checks above always read the sealed run.

```powershell
$paths = @('--vendor', '.artifacts/vendor/llama-cpu.zip',
           '--assets', '.artifacts/unity-native-0.8.0/Assets',
           '--broker', '.artifacts/review-host')
python -I -B -S benchmarks/providers08/capture.py @paths --probe
if ($LASTEXITCODE -ne 0) { throw 'Wiring check failed' }
python -I -B -S benchmarks/providers08/capture.py @paths --record .artifacts/providers08-replay
```
