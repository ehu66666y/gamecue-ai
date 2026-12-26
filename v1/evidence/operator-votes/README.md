# When three encoders agree on the wrong verb

[简体中文](README.zh-CN.md) · [Scores](votes.jsonl) · [Recomputed counts](report.json) · [Measurement code](../../development/vote_study.py)

**All three encoders chose rinse** for “The white cup can skip the rinse. Please dry it, though.” See [pottery_bench line 64](../../development/relay/voices/events/dialogue.tsv#L64). The player mentioned the very operation they wanted to skip.

## What this measures

The [two open development scenes](../../development/relay/voices) contain 192 English and Chinese exchanges. Of these, 96 should produce a preview, 48 should hold and 48 should cancel. To isolate the effect of agreement, this diagnostic takes only the latest message and ranks four registered verbs. It omits dialogue history, object binding, permission checks and withdrawal detection. Scoring uses the answer key only after inference. The experiment performs no game action. These forced choices cannot be interpreted as the runtime's error rate.

| Policy | Correct verb | Wrong verb | Voted on hold | Voted on cancel | Abstained |
| --- | ---: | ---: | ---: | ---: | ---: |
| BGE Small zh | 73 | 23 | 48 | 48 | 0 |
| BGE Small en | 54 | 41 | 45 | 48 | 4 |
| Nomic v1.5 | 50 | 40 | 42 | 44 | 16 |
| Mean of three scores | 77 | 19 | 48 | 48 | 0 |
| Majority | 55 | 30 | 37 | 40 | 30 |
| Unanimous | 36 | 1 | 17 | 11 | 127 |
| Unanimous, mean gap ≥ 0.08 | 20 | 0 | 7 | 2 | 163 |

Of 65 unanimous choices, 36 identified the intended verb. The remaining 29 would be inappropriate even before considering object selection. Abstention earns no credit for understanding a cancellation. The exploratory 0.08 margin reduces coverage and still ranks an operation for two withdrawals. Check intent, cancellation, live objects and permissions independently, with confirmation in the host.

## Reproduce the comparison

The Windows x64 CPU run used four threads and the three Q8_0 development encoders from [model replacement](../model-swap/m1). The first line pins model hashes, dimensions, prefix and input digest. Each subsequent row holds the case ID, the verb order, and three arrays in that order for Chinese BGE, English BGE and Nomic, respectively. For each verb, average the three highest cosine scores among aliases in the input language. Average the two views of the message, original and pronoun-substituted, then round to nine decimal places. Ties abstain. A majority needs two votes. The gap compares the top two averaged scores. A preliminary count broke ties by list order. Requiring a unique top choice removed two ties from the initial 67 agreements.

Recompute counts at the repository root with Python 3.11+. Verification needs only the fixed inputs and recorded scores.

```powershell
python -ISB -X utf8 v1/development/vote_study.py verify --out v1/evidence/operator-votes --pin 519a578524f7ec334eb3b61046b0bce49d31c6be6a4cecace96f4aa1d2637a6f
```

For fresh inference, set `$speech` to the original 0.9.7 `speech.bin`, `$engine` to the approved Godot 4.8 executable, `$native` to its native library directory and `$state` to the swap result containing the fixed development encoders. Use a new output path. An empty cache forces encoding. Here the empty-cache run and the cached run produced identical score files. The 489 distinct strings per encoder include aliases and both input views.

```powershell
python -ISB -X utf8 v1/development/vote_study.py capture --binary $speech --engine $engine --runtime $native --state $state --cache .artifacts/vectors --out .artifacts/new-votes
```
