# 0.9.5 test record

[简体中文](TESTING.zh-CN.md) · [Download and integrate](README.md) · [Raw data and interactive charts](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-AI-0.9.5-evidence.zip)

**0.9.5 is an early test of 1.0 only. A more complete 1.0 release will follow.** The reader got 650 of 704 decisions right, short of 95%. Require confirmation and recheck the object and permissions at execution.

| New scenes | G | H | Total |
| --- | ---: | ---: | ---: |
| Exact opening | 232/256 | 235/256 | 467/512 |
| Exact reply | 91/96 | 92/96 | 183/192 |
| Withdrawal recognized | 56/56 | 55/56 | 111/112 |
| Incorrect effects if all suggestions were approved | 0 | 1 | 1 |

A correction in H picked an object from an explanation. Another line missed a withdrawal. The test host observed no unauthorized writes. Withdrawals are already in the opening and reply totals. A proposal needs both the correct verb and the correct object.

## What each test measures

- Each set has four fictional settings with conversational Chinese and English. The reader and scoring rules were locked before separate AI sessions wrote and reviewed the cases. Predictions were sealed before revealing keys. The primary score uses the author's intent. Shared AI authorship limits independence. These are synthetic tests.
- Identical inputs went through .NET, Godot and Unity's bundled Mono outside the editor. Decisions agreed across hosts and each line counts once. All 420 three-turn regression sequences passed separately on known cases.
- On the Windows test machine, opening P95 in G/H was 0.667/0.706 ms for .NET, 0.842/0.746 ms for Godot and 1.245/1.050 ms for Mono, including first use. One .NET first decision took about 100 ms. These are command timings only. Rendering, network and generative models have separate costs.
- The model swap test used real local models. Renaming a model reused 48/48 cached vectors without another fit. Cache reuse does not measure command accuracy or artistic quality.

[Test your own scenes](Developer/field/README.md). Replace or remove the target and expire a request between confirmation and execution. Check that stale requests fail. These teaching examples cannot establish performance in large levels, on phones or on physical devices.
