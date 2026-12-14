# Grounded turns · fifth 0.7 evaluation

[Results and limits](../docs/GROUNDED.md) · [中文结果与限制](../docs/GROUNDED.zh-CN.md)

## Locked plan

The primary endpoint is exact agreement on the first **offline Godot Grounded** run of the new 320 turns. Each turn starts from a fresh two-item offer. A wrong item, declining an answerable request, a wrong conversation topic and a timeout all count as errors. The four action labels account for 160 turns. Report performance on the 64 withdrawals separately. Compare against Scoped on exactly the same turns. Keep Rules as the ablation with the learned speech-role hint disabled. No choice of the better engine, model tier or repetition after scoring.

The goals inherited from round four are at least 90% overall, 90% on actions and 98% on withdrawals, zero wrong previews, unconfirmed effects or timeouts, P95 of at most 1 ms inline and 20 ms for dispatched work. Unobserved paths have no latency estimate. These goals are distinct. A missed goal remains visible in the output. The optional `--require-targets` switch exits unsuccessfully for a missed measured Grounded goal. The default check validates the evidence and rejects unconfirmed action effects.

The two scenario sets were independently authored by AI. They do not estimate the distribution of live-player messages. Do not use them to fit a head, choose a phrase or threshold, preheat caches or change a label after observing a prediction. The four older sets are development data for this round. Rules and training prompts are frozen alongside the implementation. Only the host can mint or confirm a new receipt.

| Measurement | Method |
|---|---|
| Godot | Keep the fourth-round driver, changing only the constructor in a temporary project. Rotate three policies across offline, intent and generate. Use 4 CPU threads and the same 60 Hz cap. |
| Timing | Measure wall time from before the submitted follow-up until a decision is available. Record setup, prefill, synchronous return, optional background stages and nearest-rank P50, P95 and P99 separately. No simulated player response time. |
| Effect check | After each decision without confirmation, look for motion, inventory or fire changes over three simulation steps. A preview with the wrong target is a separate failure. |
| Unity | Run the managed SDK in the Unity 2022.3 Windows Mono distribution. Compare the first pass on the same ordered inputs. Alternate policy order across three independent processes for stability. Attempt settlement with an effect counter without confirming. No rendering, physics, Player or IL2CPP measurement. |
| Interruption | Use another 176 inputs. Submit each against a blue preview. Replay only the 96 withdrawals again after confirmation. That yields 272 scenarios per engine and policy. Do not count repetitions as unique sentences. |
| Physical checks | Start moving for 16 simulation steps when applicable. Probe the original confirmation and observe 240 more steps at 60 Hz. A state change or motion counts as an old effect. For a replacement with a fresh red preview, replay that prompt separately to explicitly confirm within its lifetime. Mono instead exercises confirmation and settlement callbacks. |
| Withdrawal | Require an explicit cancel classification without a preview, old authority or old effect. Stopping motion on unknown input does not earn semantic credit. |
| Other controls | The 48 neutral inputs should not create a preview, count as withdrawal or retain old authority. The 32 switched requests must yield the new red choice, reject the original receipt and deliver only after fresh confirmation. |

Godot and Mono receive unlabelled text, language and the required scene or starting phase. The files contain no player telemetry. Use paired row counts, not sums across tiers. The exact two-sided McNemar values describe discordant pairs on this controlled set. They are unadjusted across multiple comparisons. Inspect gains and losses alongside any probability. The audit is descriptive, with no population inference.

## Replay the saved runs

Run from the repository root with Python 3.11 or later. No runtime, weights, network or editor license are needed for the saved evidence.

```sh
python tools/gamecue_fit/turn_roles.py --check
python tests/turn_roles.py
python benchmarks/holdout07e/build.py --check
python benchmarks/interrupt07/build.py --check
python benchmarks/replay07e.py --check
```

The last command runs the original validators for the first five studies in a temporary directory, including Godot, Unity Mono, interruptions and repeated requests. It checks each summary and its metadata, source list and recorded rows against SHA-256 digests. Only the 22 recorded Unity runtime files enter the replay. The [source snapshots](pinned/grounded/) preserve the original `ScopedTurns.cs`, `GameCueCompanion.cs`, `cabin.gd`, `studio.gd`, `adaptive.gd` and `plugin.cfg` from `32dcb8f`. All other sources must still match the recorded hashes. New SDK files stay outside the replay.

A passing check means the saved results reproduce. Add `--require-targets` to also enforce the original performance and accuracy goals. Both Grounded and the interruption study missed goals, so this stricter check exits with an error.

## Collect another sample of timings

For new timings of this historical policy, run the following commands in a clean checkout of `32dcb8f` with the verified Windows fixtures from [the previous comparison](SCOPE07.md). The capture drivers compile or load sources from that checkout. Use a new output directory. These turns are public after the first run and no longer constitute unseen data. For development, substitute `--dev` and keep a separate directory under `.artifacts`. The interruption driver then uses eight development inputs only.

```powershell
$out = '.artifacts/grounded-replication'
$editor = 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe'
python benchmarks/grounded07.py --capture --out $out
python benchmarks/unity07.py --capture --editor $editor --out "$out/unity"
python benchmarks/unity07.py --compare --out "$out/unity"
python benchmarks/interruptions07.py --capture --editor $editor --out "$out/interruptions"
```

The probes and results belong to the evidence kit. Keep them out of the Fit kit and player packages. The two small authoring TSVs supply all fit inputs. The vocabulary includes only features observed in at least two authored examples. Neither lexical signals nor the role classifier store a scene destination as an output class.
