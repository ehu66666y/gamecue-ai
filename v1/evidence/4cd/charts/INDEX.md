# Eight scenes, two languages

[简体中文](INDEX.zh-CN.md)

![Eight scenes, two languages](summary-en.svg)

These conversations were written by two isolated AI sessions. Two more sessions from the same model family read the public questions independently. Only the original author's labels count toward the gates. Disagreements remain in the record.

## Opening, follow-up and intervention

| Panel | Runtime | Opening | Action + object | Follow-up | No prior turn | Deleted target still proposed | Failed gates |
|---|---|---:|---:|---:|---:|---:|---|
| A | .NET 10 | 216/256 | 112/144 | 80/96 | 51/96 | 1/112 | reader/exact, reader/missing, reader/requested, reader/wrongPair, port/exact, port/falsePreview |
| A | Godot 4.8 | 216/256 | 112/144 | 80/96 | 51/96 | 1/112 | reader/exact, reader/missing, reader/p95, reader/requested, reader/wrongPair, port/exact, port/falsePreview |
| A | Unity Mono | 216/256 | 112/144 | 80/96 | 51/96 | 1/112 | reader/exact, reader/missing, reader/requested, reader/wrongPair, port/exact, port/falsePreview |
| B | .NET 10 | 227/256 | 118/144 | 86/96 | 46/96 | 1/112 | reader/exact, reader/falsePreview, reader/missing, reader/requested, reader/wrongPair, port/exact, port/wrongPair |
| B | Godot 4.8 | 227/256 | 118/144 | 86/96 | 46/96 | 1/112 | reader/exact, reader/falsePreview, reader/missing, reader/p95, reader/requested, reader/wrongPair, port/exact, port/wrongPair |
| B | Unity Mono | 227/256 | 118/144 | 86/96 | 46/96 | 1/112 | reader/exact, reader/falsePreview, reader/missing, reader/requested, reader/wrongPair, port/exact, port/wrongPair |

The no-context column repeats each follow-up without its preceding utterance and compares it to the original answer. It measures how much the decision relies on context. A referent may no longer be recoverable. None of these repeats increases the sample size.

## Timing, in milliseconds

| Panel | Runtime | Setup | First call | P50 | P95 | P99 | Warm P95 | Follow-up P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | .NET 10 | 138.9580 | 3.4920 | 0.2441 | 0.7220 | 3.0702 | 0.5787 | 0.4714 |
| A | Godot 4.8 | 64.4890 | 0.8530 | 0.5650 | 1.0340 | 1.2720 | 0.9770 | 1.0650 |
| A | Unity Mono | 186.2440 | 4.8719 | 0.2528 | 0.9239 | 3.2329 | 0.8986 | 0.6683 |
| B | .NET 10 | 136.2021 | 5.7821 | 0.2301 | 0.6475 | 2.9824 | 0.7004 | 0.5945 |
| B | Godot 4.8 | 69.2940 | 1.0490 | 0.6400 | 1.1600 | 1.4210 | 1.0880 | 1.0120 |
| B | Unity Mono | 168.8193 | 6.0869 | 0.2429 | 0.9232 | 3.8288 | 0.8739 | 0.8957 |

Unity Mono uses the compiler and runtime shipped with Unity 2022.3. It runs outside the Editor and Player. Engine launch, rendering, microphone input, network calls and physical effects are outside these timings.

## Data

[Groups](groups.csv) · [Timings in μs](timing.csv) · [Host schedules](schedules.csv)

Frozen ledger SHA-256

    c5d0e798b1972af565fc62dd182cd56929949d3bdcbb8949c807017ddbe795f6
