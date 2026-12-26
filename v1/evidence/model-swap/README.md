# M1 · What changes when you replace an encoder?

[中文](README.zh-CN.md) · [Work per encoder](m1/work.tsv) · [Elapsed time](m1/times.tsv) · [Build identity](m1/study.json)

We put four pinned F16 files into two empty directories. Three development models ran together. Qwen3 used the same recipe in a separate run. Each group ran 13 commands. All four encoders selected Q8_0 automatically and fitted one `yard.gate` task head. The base models kept their original weights.

| Change per encoder | New vectors | Reused | Fit head | Calibrate | Replay validation |
|---|---:|---:|:---:|:---:|:---:|
| First build | 20 | 0 | Yes | Yes | Yes |
| Activate from cache | 0 | 20 | No | No | Yes |
| Rename the files and apply again | 0 | 20 | No | No | Yes |
| Edit one validation line | 1 | 19 | No | No | Yes |
| Edit one calibration line | 1 | 19 | No | Yes | Yes |
| Edit one training line | 1 | 19 | Yes | Yes | Yes |

Each text edit started from the original recipe and wrote to the cache only. The active deployment digest survived the final check. The plan leaves the decision open until it can inspect a new conversion. Renaming a file still requires a content check. These observations apply to the four GGUF encoders, recipe and runtime in this recording.

| Encoder | Dimensions | First validation | Wrong active choices |
|---|---:|---:|---:|
| BGE Small Chinese v1.5 | 512 | 6/6 | 0 |
| BGE Small English v1.5 | 384 | 5/6 | 0 |
| Nomic Embed Text v1.5 | 768 | 5/6 | 0 |
| Qwen3 Embedding 0.6B | 1024 | 6/6 | 0 |

English BGE and Nomic each missed one Chinese example. All models saw the same three English and three Chinese validation prompts. Pooling these scores would overstate the sample size. `ready` describes a loadable deployment. Qualify it on new dialogue from your own game before using it.

On a Windows CPU with two inference threads, first builds took 13.52 s for the three development models together and 23.57 s for Qwen3 alone. Reapplying under new filenames took 3.23 s and 8.85 s. Each measurement covers one full offline command including process startup, file reads, digest checks and validation. Player input latency requires a separate measurement.

## Recount or repeat

The first command needs Python 3.11+ only. It checks all 26 receipts, model identities, dependencies, activation and the two tables. The last two commands repeat the experiment with a Windows native runtime and the four local weights [identified by digest](../../real_models.py). Use fresh paths for the scratch directory and the recording. Set `$developer`, `$tools` and `$models` to the assembled kit, native tools and F16 input directories.

```powershell
python -ISB -X utf8 v1/adaptation/audit.py --study v1/evidence/model-swap/m1 --pin 67ca9810d19714e32d3b46394155e13530a2020daf788cb37996bcc626504f8d
python -ISB -X utf8 v1/real_models.py --developer $developer --tools $tools --models $models --scratch .artifacts/models-work --out .artifacts/models-report
python -ISB -X utf8 v1/adaptation/audit.py --study .artifacts/models-report --record
```

The recorded kit comes from local commit `75c71bd` with manifest SHA-256 `c3bf0ad1c4782e9e2178e45d44e1ac224e42452b4d6e40fafa7b8e968a5a39b4`. Keep recordings for different versions or machines separate. Compare work counts, deployment identity and validation, allowing for different wall times.
