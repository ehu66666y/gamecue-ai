# Which previews deserve a closer look?

[简体中文](README.zh-CN.md) · [Rank a capture](rank.py) · [Fold membership and budgets](metrics.json) · [Reproduce the study](reproduce.py)

A player says “Fold the scarf. I’ll bag it myself.” If the character offers to bag it, that row deserves attention. This offline tool puts disagreements between hosts first. It then ranks previews by how the suggested verb and target relate to the words and clauses in the request.

The tool reads test inputs and completed captures. It runs without a model service and has no path to the command executor. It prints row numbers, host disagreement flags and counts. It prints no dialogue, save data or character names. A low priority can still hide an error. Nothing here grants consent or turns an uninspected row into a pass.

## Run after capture and before scoring

Use `field.py` in the developer kit to prepare and capture a scene. Replace the file paths below and save the SHA-256 printed by capture in `$seal` and pass it as `--seal`. Requires Python 3.11 or later and its standard library.

```sh
python -I -B -S -X utf8 review/rank.py --public trial/public.json --results trial/capture.json --seal "$seal" --limit 10
```

Rows are one-based indexes into `scene.cases` in `public.json`. Increase `--limit` if host disagreements exceed the budget. Inspect the top rows and sample some of the rest at random. Score the whole set again after a fix. Keep `private.json` separate. The ranker never reads it. The input files themselves can contain dialogue, so keep them on a controlled machine.

The tool accepts cold `gamecue.field.v1` captures, up to 16 MiB per file with at most 8,192 cases and 256 scenes. Each scene can contain up to 128 visible objects. Split larger captures by level. A matching digest ties files together. It cannot establish their origin. Run scripts only from a trusted kit.

## How the queue is built

The mapper replaces public aliases in each scene with actor, verb and object slots. A linear model with 157 signed int8 coefficients uses clues such as the position of a correction, whether the final clause names the proposed object, and whether only a previous offer supplies the verb. Scores have ordinal meaning only. Ties keep input order.

We used the original passive decisions from 38 previously disclosed synthetic panels. The readers at the time proposed 6,526 actions. Of those, 85 were unsolicited or named the wrong verb or object. We paired adjacent panels and rotated held-out pairs through five folds. Feature selection, fitting and quantization used the other folds. The budget is rounded up in each fold before summing. A single version may behave differently.

| Review budget | Rows inspected | Errors found / 85 |
| ---: | ---: | ---: |
| 1% | 67 | 15 |
| 3% | 199 | 25 |
| 5% | 328 | 30 |
| 10% | 654 | 44 |
| 20% | 1,306 | 57 |

As a second check, fitting only the earlier 24 panels and ranking the next 14 found 17 of 35 errors in the first 243 of 2,428 previews. This split tests drift across versions. The historical data are synthetic and include follow-ups. The CLI accepts single-turn field captures. Missed requests that produce no preview need a separate check, as do cancellations, object replacements and actual writes.

Run `python -I -B -S review/reproduce.py` to refit the [slot signatures](cases.json) and verify every coefficient and count. Run `python -I -B -S review/check.py` to test mismatched digests, missing rows, invalid actions and output boundaries.
