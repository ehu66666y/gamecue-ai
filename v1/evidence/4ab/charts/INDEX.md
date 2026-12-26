# Eight scenes, two languages

[简体中文](INDEX.zh-CN.md)

![Eight scenes, two languages](summary-en.svg)

These conversations were written by two isolated AI sessions. Two more sessions from the same model family read the public questions independently. Only the original author's labels count toward the gates. Disagreements remain in the record.

## Opening, follow-up and intervention

| Panel | Runtime | Opening | Action + object | Follow-up | No prior turn | Deleted target still proposed | Failed gates |
|---|---|---:|---:|---:|---:|---:|---|
| A | .NET 10 | 230/256 | 124/144 | 90/96 | 65/96 | 0/112 | reader/exact, reader/falsePreview, reader/requested, reader/wrongPair, port/exact, port/falsePreview, port/wrongPair |
| A | Godot 4.8 | 230/256 | 124/144 | 90/96 | 65/96 | 0/112 | reader/exact, reader/falsePreview, reader/requested, reader/wrongPair, port/exact, port/falsePreview, port/wrongPair |
| A | Unity Mono | 230/256 | 124/144 | 90/96 | 65/96 | 0/112 | reader/exact, reader/falsePreview, reader/requested, reader/wrongPair, port/exact, port/falsePreview, port/wrongPair |
| B | .NET 10 | 244/256 | 134/144 | 93/96 | 55/96 | 1/112 | reader/missing, reader/requested, reader/wrongPair |
| B | Godot 4.8 | 244/256 | 134/144 | 93/96 | 55/96 | 1/112 | reader/missing, reader/p95, reader/requested, reader/wrongPair |
| B | Unity Mono | 244/256 | 134/144 | 93/96 | 55/96 | 1/112 | reader/missing, reader/p95, reader/requested, reader/wrongPair |

The no-context column repeats each follow-up without its preceding utterance and compares it to the original answer. It measures how much the decision relies on context. A referent may no longer be recoverable. None of these repeats increases the sample size.

## Timing, in milliseconds

| Panel | Runtime | Setup | First call | P50 | P95 | P99 | Warm P95 | Follow-up P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | .NET 10 | 117.2603 | 5.9150 | 0.2420 | 0.6732 | 1.1874 | 0.5856 | 0.5726 |
| A | Godot 4.8 | 65.8330 | 1.2250 | 0.5630 | 0.9460 | 1.2250 | 1.0290 | 1.0430 |
| A | Unity Mono | 144.2346 | 9.6111 | 0.2915 | 0.8975 | 2.2450 | 0.8900 | 0.7937 |
| B | .NET 10 | 116.5894 | 3.6691 | 0.2851 | 0.8233 | 1.2194 | 0.6457 | 0.6575 |
| B | Godot 4.8 | 64.1880 | 0.7830 | 0.5610 | 1.0700 | 1.2930 | 1.0580 | 1.2310 |
| B | Unity Mono | 148.2045 | 7.9225 | 0.3415 | 1.2504 | 2.1983 | 0.9309 | 0.8109 |

Unity Mono uses the compiler and runtime shipped with Unity 2022.3. It runs outside the Editor and Player. Engine launch, rendering, microphone input, network calls and physical effects are outside these timings.

## Data

[Groups](groups.csv) · [Timings in μs](timing.csv) · [Host schedules](schedules.csv)

Frozen ledger SHA-256

    7c1967efd962470634a6cac045bde2ec63530f447e72050da4a1578455385e6d
