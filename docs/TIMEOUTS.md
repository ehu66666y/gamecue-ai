# Specialist deadlines and cancellation

[中文](TIMEOUTS.zh-CN.md) · [Fitting and profiles](SPECIALIZATION.md) · [Frozen measurements](../benchmarks/results/2026-12-14-busy08/summary.json)

When an encoder runs past its deadline, keep the stationary action or authored reply. If the next request returns `busy`, return to the game loop. A later player request can try again. Never retry an expired command automatically.

| Result | What happened |
| --- | --- |
| `timeout` | The request expired. A worker may still be finishing its current encoder call. |
| `busy` | The client or the shared bundle is occupied. This request launches no worker and queues no command. |
| `budget` | The remaining time could not cover the next measured pass. |
| `halted` | A local stop phrase or profile guard selected the fallback. |
| `backendError` | A worker could not start or an encoder failed, for example by returning an incomplete batch. |
| Empty dictionary after cancellation | Discard the preview. An invalid request can also return an empty dictionary. |

Stop remains available during inference and while a worker drains. `cancel_current()` ends the pending call immediately. For control previews, a local stop or a higher revision for the same actor also retires that actor's pending specialist request. An identical request coalesced by the frame policy shares the original inference. Every caller must check its own current actor, revision, scene, target and deadline before displaying a preview. Movement still needs confirmation.

The native adapter receives cancellation when its own operation ends early. A custom encoder must observe its deadline and cooperate with cancellation. A host call already in progress can finish later. Its completed operation cannot replace a newer decision or start a follow-up batch. Bundle teardown still joins its threads before releasing their resources.

## Reading the measurements

The Fit evaluator includes every attempted reply in the timing sample. Accuracy uses the first pass for each case. A fallback matches only if it was expected. `busy` appears in summary metrics only when nonzero. `timeouts` counts expired calls, `skipped` counts budget skips and `deadlineMisses` in Fit counts wall times above the requested budget. A reported worker duration is kept even when its decision arrived too late. A zero in the CSV can indicate that no worker timing was available.

After recording a busy reply, Fit yields one process frame before submitting the next example. This delay is outside both calls. The evaluated request runs once. Query batches remain unpaced. To replay a saturated caller with the same trusted local kit, call `measure.evaluate(..., yield_after_busy=False)`. The adaptive optimizer treats any busy reply as a failed deadline, even when the fallback happened to match.

For fitting, use a matching native adapter. Older adapters may omit pooling metadata. The runner reports the missing capability before extracting the batch.

## Two logical processors, 16 ms

In the [controlled probe](../benchmarks/results/2026-12-14-busy08/probe.tsv), an encoder took 160 ms with an 18 ms allowance. Both runs confirmed the old worker was still alive. An immediate review in 0.7.0 returned `backendError`. The development build returned `busy` in 94 µs. Both replies kept the actor stationary. Stop remained local. A new request after the worker finished produced a preview requiring confirmation.

For the native run, Godot 4.8 on Windows x64 had access to two logical processors on a Ryzen 9 9950X3D2, verified with affinity mask `0x5`. The 0.7.0 adapter, three frozen encoders and fitted ferry profile were unchanged. Each batch repeated the same 48 control cases and 16 questions three times. Guarded mode covered control only. The other five modes covered both tasks. Each schedule ran four batches in [interleaved order](../benchmarks/results/2026-12-14-busy08/protocol.json).

| Submission schedule | Attempts | Busy | Timeout | Wall time over 16 ms | Backend errors | Wrong movement previews |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Submit again immediately | 4,416 | 1,120 | 702 | 702 | 0 | 1 |
| Yield one process frame after recording busy | 4,416 | 2 | 981 | 982 | 0 | 1 |

An immediate caller can consume hundreds of examples while one worker drains. Yielding let more requests reach inference. **Parallel and review still timed out on 980 of their combined 1,536 attempts** in the second schedule. One fast call timed out. A guarded low-confidence fallback crossed 16 ms without a timeout status. Auto had no timeouts in those batches. The two wrong previews both came from `zh-shore-8` in review mode. It proposed the pier when shore was expected. Neither preview was executed.

These are repeated **validation** inputs used during fitting. The 8,832 attempts involve only 64 distinct examples. They cannot estimate accuracy on new wording or another machine. Eight earlier pilot batches are preserved separately. They include 929 busy and 694 timeout replies with immediate submission, and 2 busy and 848 timeout replies with a frame yield. The pilot scripts evolved during diagnosis. Their results are excluded from the table.

## Verify the records

The [offline checker](../benchmarks/results/2026-12-14-busy08/verify.py) uses the Python standard library. From the repository root run

```sh
python -B benchmarks/results/2026-12-14-busy08/verify.py --check
```

The checker joins [case IDs](../benchmarks/results/2026-12-14-busy08/cases.tsv) with [attempts](../benchmarks/results/2026-12-14-busy08/timing.tsv), reconstructs the 16 original CSVs, checks every SHA-256 and recomputes the summary. It also verifies both controlled probes. The six files in that directory work on their own. No game, weights or player text is needed.

## Local regression checks

Run the Python checks from the repository root. Use an imported, disposable copy of the Godot project for the last command. These checks use a controlled encoder and need no model, network or GPU.

```sh
python -B tests/fit.py
python -B tests/adaptive_fit.py
godot --headless --path path/to/godot-copy --script res://tests/edge.gd
```

The edge test holds an encoder across a deadline, verifies a stationary busy response and immediate stop, releases the encoder and submits a new revision. It also checks manual cancellation, actor isolation, shared requests, stale callbacks, a genuine short batch, an unrelated intent call on the occupied bundle and refusal to start a second auto batch after cancellation.
