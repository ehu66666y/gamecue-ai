# A2 · Would the same speaker gesture on the same line?

[中文](README.zh-CN.md) · [Scoring protocol](../../performance/context_study/PROTOCOL.md) · [All counts](a2/summary.json) · [64 situations](a2/contexts.tsv) · [Next blind comparison · A3](TRANSFER.md) · [A1 comparison](a1/summary.json)

**The tone table helped when delivery changed. It missed changes in the story.** When only the plot or an observation changed, the directed worker gave the same answer on both sides of all 16 pairs. Half the individual answers were correct, yet the worker distinguished none of these situations. When only the tone changed, 14 out of 16 pairs matched the author.

![All methods scored zero on plot and observation pairs. The directed worker matched both sides on 14 of the 16 tone pairs.](pairs.svg)

| Method | Individual | Pairs | Extra lifts | Missed lifts | Begin P95 | Background P95 |
|---|---:|---:|---:|---:|---:|---:|
| [Local habit](a2/nominated.tsv) | 30/64 | 2/32 | 10 | 20 | 150 µs | None |
| [Original](a2/nominated.tsv) | 31/64 | 0/32 | 1 | 32 | 437 µs | 256 ms |
| [Compact](a2/nominated-compact.tsv) | 39/64 | 8/32 | 2 | 23 | 423 µs | 102 ms |
| [Compact with tone](a2/nominated-directed.tsv) | 46/64 | 14/32 | 1 | 17 | 429 µs | 116 ms |

The local policy could choose another gesture. Its eight nods matched neither stillness nor an index finger lift. The other three runs nominated the same gesture for the same quantized 0.5B worker to review. All 64 requests in each run received a reply. Begin measures the Godot submission call. The worker responds asynchronously. Both measurements exclude startup. A partially simulated game clock samples the pose 80 ms after a decision. Frame times and the safety of gameplay commands require separate tests.

## How this was measured

- In each pair the author kept the actor, beat and two other conditions fixed. One AI session [recorded preferences](a2/author.tsv). A separate session in the same model family received a [shuffled script](a2/blind.tsv) and [graded each situation](a2/review.tsv) independently. They agreed on 64/64. This is a deliberately contrasting synthetic set with no human raters.
- The game received context markers only. It never saw the bilingual notes or the votes. English BGE and Nomic compiled a [998-byte table](a2/delivery.tsv) during development. The game used the table, offline worker and animation policy. Any improvements informed by this result require a fresh assessment.
- The [first project check](a2-preflight/freeze.json) stopped before inference. The sample picked a random save directory name on each build, changing the project digest. We retained the [initial receipts](a2-preflight/signed-inputs.json). In the temporary study only, each arm now uses a stable name inside an isolated data folder. The player build remains unchanged. We [sealed all three projects again](a2/sealed.json) and ran each once. Verification reconstructs the first method digest and checks that the ballots, prompts and scoring code stayed intact.

Run the following at repository root to verify the recording without engines or weights.

```powershell
python -ISB -X utf8 v1/performance/context_study/preflight.py
python -ISB -X utf8 v1/performance/context_study/study.py verify --study v1/evidence/acting/a2 --pin 0f995734f428c3051f35505f2e7f6f8edcf282c0eb069a211aa618805a872e7c
python -ISB -X utf8 v1/performance/context_study/chart.py
```
