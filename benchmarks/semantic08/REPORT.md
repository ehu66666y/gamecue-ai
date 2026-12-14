# Public development panel R · single-query retrieval

[中文](REPORT.zh-CN.md) · [Method and transfer commands](README.md) · [Evidence](development/raw.json) · [Computed report](development/report.json)

The guarded rule matched **104 of 192** route-and-target decisions, up from **87** for full-command BGE. On 120 requested previews, it identified the intended item 39 times, up from 24. It made no wrong preview on these examples. It still missed **81** requests.

R was already public development material. Its descriptions, anonymous inputs, aggregate baseline results and unlabelled score patterns informed the design. The source and predictions were fixed before joining the per-row key. We used no supervised fitting. A fresh panel is needed to measure transfer.

## What improved

| Rule | Exact / 192 | Correct previews / 120 | Unwanted / 72 | Wrong item / 120 | No preview when requested / 120 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Host grammar | 65 | 0 | 0 | 0 | 120 |
| Full-command BGE | 87 | 24 | 2 | 0 | 96 |
| Focused cue, original thresholds | 89 | 24 | 0 | 0 | 96 |
| Unique token coverage alone | 97 | 32 | 0 | 0 | 88 |
| Coverage with BGE confirmation | 97 | 32 | 0 | 0 | 88 |
| Add noun-free and fragment agreement | 106 | 41 | 0 | 1 | 78 |
| **Also require full-label agreement** | **104** | **39** | **0** | **0** | **81** |

Literal coverage accounts for **32** correct previews. BGE confirmation preserved every one of them here. Beyond literal coverage, the semantic branch added **7** correct previews. All three similarity scores use a single BGE vector. Agreement does not give independent corroboration by multiple models.

The looser rule got two more examples right and recommended the wrong object once. The full-label check withheld all three of those recommendations. The guarded rule was the primary candidate before scoring, so the higher-scoring alternative remains a diagnostic.

| Requested intent or situation | Full-command BGE exact | Guarded exact |
| --- | ---: | ---: |
| Named attribute | 21 / 36 | 32 / 36 |
| Meaning or function | 2 / 36 | 7 / 36 |
| Relative location | 1 / 24 | 0 / 24 |
| Self-correction | 0 / 24 | 0 / 24 |
| Ambiguous | 19 / 24 | 21 / 24 |
| Background remark | 20 / 24 | 20 / 24 |
| Absent object | 12 / 12 | 12 / 12 |
| Cancellation | 12 / 12 | 12 / 12 |

There were **18 helpful changes and one regression** against full-command BGE. The lost correct answer concerned location. This benchmark has no spatial relation solver or correction history. The two avoided unwanted previews were both ambiguous English requests. Zero observed wrong previews is limited evidence on 72 unrequested and 120 requested items, especially on familiar development data.

Chinese exact decisions rose from 42 to 55 of 96, and correct previews rose from 9 to 22 of 60. English exact decisions rose from 45 to 49 of 96, and correct previews rose from 15 to 17 of 60. The two languages use independently written inputs.

## What the host allowed

The original host offered alternatives on 128 rows, including 93 requested previews. All 64 other decisions remained unchanged. The guarded method answered 39 of the 128 offers. Of the other 89, 42 stopped before encoding, 44 lacked a decisive descriptor result, and 3 failed the final full-label check.

The 81 missed requests comprise 27 without an offer and 54 with an offer. Seven non-preview routes also remained wrong. We counted every row, including all abstentions.

## CPU measurements

Windows x64, .NET SDK 10.0.303, two native threads and the verified 0.7.0 CPU package. Each language and rule used its own process. Models were BGE-small v1.5 Q8_0, 512 dimensions for Chinese and 384 for English. Each process ran five passes in fixed order. Pass one was excluded from warm measurements. Each retained query was encoded afresh.

| Language and rule | Warm calls with encoding | p50 / p95 for those calls, ms | p95 across all offered calls, ms | Cached vectors | Build all six scopes, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chinese full command | 280 | 1.963 / 3.011 | 3.011 | 23 | 52.762 |
| Chinese guarded | 188 | 0.967 / 1.573 | 1.535 | 81 | 111.044 |
| English full command | 232 | 2.887 / 4.326 | 4.326 | 23 | 65.577 |
| English guarded | 156 | 1.330 / 2.329 | 2.147 | 100 | 197.304 |

These are measured retrieval calls from text processing through choice. They exclude startup, file verification, index building, the host parser, game frames and transport. The guarded rule encodes fewer and usually shorter queries. Its timing distribution covers a different mix of requests. Run order and machine load may affect these measurements.

Building one guarded scope took a median 16.568 ms in Chinese and 27.755 ms in English. Cache preparation can exceed a frame budget. A game integration would need to build outside the frame loop and invalidate affected entries when labels or allowed candidates change.

## Verification

Every rounded raw BGE score vector and selected target matched [the earlier capture](../results/2026-12-14-advice08/predictions.json). All five passes agreed. A fresh index in reverse candidate order preserved every decision and permuted each vector as expected. The separate transfer workflow was rehearsed on R, reproducing all 256 policy records after excluding timing fields.

The [sealed prediction file](development/seal.json) has SHA-256 `B1DB120DEB7CD737C4E6460D6D300B28D945FF6DA65619BA2A113D91D5CB00F9`. Run the following from the repository root to verify the checked-in experiment without model files.

```powershell
python -B benchmarks/semantic08/verify.py --check
```
