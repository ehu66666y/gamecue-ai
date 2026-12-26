# GameCue AI 1.0.0 measurements

[简体中文](README.zh-CN.md) · [Raw traces and verifier](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-evidence.zip) · [Panel CSV](replays.csv) · [Release](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0)

**1,388 of 1,408 conversations matched (98.58%).** Both sets of synthetic English and Chinese conversations informed development. In their original independent trials, RC1 scored [657/704 with five wrong previews](../evidence/4ab/charts/INDEX.md) on panels 4A and 4B. RC2 scored [609/704 with 13 wrong previews](../evidence/4cd/charts/INDEX.md) on 4C and 4D. Version 1.0.0 replayed those same sets. There is no fresh blind trial for this release.

| Release, per host | Result | Interpretation |
|---|---:|---|
| First turns | 1,007/1,024 | 256 per panel. Warm starts and removals are controls |
| Final turns with context | 381/384 | Two missing opening previews were recorded separately |
| Requested actions | 749/768 | 19 missed previews, including one false cancellation |
| Explicit withdrawals | 224/224 | No executable preview may survive a cancellation |
| Unwanted previews, wrong pairs, unintended simulated writes | 0, 0, 0 | Recheck identity, generation and permission on confirmation |

Actions and withdrawals are subsets of the first two rows. One further error requested clarification on a no-action turn. The three hosts agreed on all non-timing fields. Repeated hosts, warm calls, target removals and 16 confirmation schedules do not increase the number of independent conversations. These tests use no live saves, physical robot or mobile device.

## Latency

![First-turn P95 for each panel and host with a 1 ms reference line](latency-en.svg)

**The release missed some predeclared thresholds.** On Windows x64, .NET and Godot exceeded 1 ms in 4A, and Godot and Mono exceeded it in 4B. Unity uses the compiler and Mono from 2022.3 outside the editor. Each panel includes its first call and reports the 244th ordered duration of 256 cold-run inputs. This measures local command reading only. Initialization, optional story inference, player confirmation, navigation and physics are separate.

Godot P95 in the preceding development run was 0.899, 1.092, 0.943 and 1.151 ms. During the release replay other local work was running. These runs cannot isolate the effect of build changes from machine load. The [CSV](replays.csv) retains both `before` and `release` timings. [Protocol](../assessment/PROTOCOL.md)

## Reproduce the scores

Extract the [evidence asset](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-evidence.zip) and run this command with Python 3.11+ from the directory containing `v1`. No models or network are required.

~~~sh
python -ISB -X utf8 v1/release/check.py
~~~

The verifier checks original ledgers, input projections, 72 traces, panel reports and the CSV. Exit code zero means the records reproduce. The output preserves `protocol passed False` where a threshold was missed. For a new build, see the [source guide](../README.md) and [development cases](../development/relay/README.md).

[Model changes](../evidence/model-swap/README.md) · [Voting errors](../evidence/operator-votes/README.md) · [Optional gesture memory](../evidence/acting/EPISODES.md)
