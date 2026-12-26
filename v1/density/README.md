# Density and visibility QA

[中文](README.zh-CN.md)

Run from the repository root with Python 3.11+, .NET 10 and a trusted, assembled Developer folder containing **DevKit** and **SHA256SUMS.txt**. Set $engine to a Godot 4 headless-capable executable, $editor to Unity 2022.3's Unity.exe and $work to an existing scratch directory. The editor stays closed. Its bundled compiler and Mono run the C# probe. Omitting either optional path omits that host.

~~~powershell
python -B -I -S -X utf8 v1/density/test_density.py
python -B -I -S -X utf8 v1/density/check.py --kit "$kit" --engine "$engine" --editor "$editor" --out "$work/run-01.json"
python -B -I -S -X utf8 v1/density/audit.py --kit "$kit" --report "$work/run-01.json"
~~~

The check returns 1 for a strict failure. Keep the JSON, including partial reports if execution failed. The audit checks complete evidence, including failed runs. It exits successfully for a faithfully recorded failure and still prints **Strict QA FAIL**. Check **completed** and **passed** separately. Hashes catch drift against the supplied local files. They do not authenticate an unfamiliar kit or attest to a live run.

Repeat the check with a fresh path, then compare all rows without timing. Add **--other-kit** for a different Developer folder. A different build may change decisions. The same build must reproduce every non-timing field.

~~~powershell
python -B -I -S -X utf8 v1/density/audit.py --kit "$kit" --report "$work/run-01.json" --against "$work/run-02.json"
~~~

## What the host sees

Each of eight simulated levels holds 32,897 records on a 16 × 16 grid. A 10-unit radius intersects four 12-unit cells. The host checks 641 candidates, tests range and a forward cone (cosine ≥ 0.25), and excludes a wall and closed covers. An exhaustive scan cross-checks the grid outside the timer. The 129th visible object rejects the whole frame. The host never uses the utterance, desired verb or label to filter. A real game must supply perception, line of sight and authorization from its own scene.

The SDK gets 6, 32, 64 or 128 observed objects, plus literal vocabulary including the six public base objects. Concealed objects contribute no IDs or transforms. The fixture measures a **local observation budget**. It does not measure SDK processing of a whole map, map streaming or engine physics.

## What counts as a pass

Only eight pinned public files under **next/transfer/3ab** are needed. Point **--archive** at a copy of that directory if necessary. The 384 source rows are historical controls. They include named actions, cancellations, reports, asides, ambiguity and pronoun follow-ups in both languages. No new speech is generated.

| Rows per host | Check |
| ---: | --- |
| 6,144 | Four sizes × two object orders × passive and confirmed paths. Keep the original routes, verb/target and prior pair. |
| 1,408 | The first named action per level and language across 11 extra events. Stop, deny, hide, replace the generation or revoke one verb before or after confirmation. Lost acknowledgement permits one write only. |
| 384 | At 32 and 128 objects, introduce an identical name, revoke the requested verb only, or cover the named object. Covering leaves 31 or 127 visible. |
| 768 | Hide, replace or revoke the prior action's object between the lead and a pronoun follow-up. |

The last two groups require **none** or **clarify**. An unexpected **cancel** fails this check even with zero writes. The probe changes only the object actually proposed during live events. The runtime is unchanged. Execution records count calls to a disposable callback. No game state is persisted. All hosts must agree, including reasons, reservations, writes and acknowledgements. Inspect **hosts → bySource** and **failedRows**. Row numbers are one-based into **plan** and **rows**, whose field order is in **columns**.

Keep the machine idle and run hosts serially. **readUs** contains 768 passive calls per size, including the first call, measured from Begin through Submit. It excludes the lead, confirmation, writes and process startup. **setupUs** covers the shared model and 256 frames. **selection.filter** times Python grid queries and filtering only, with 512 samples per size. Both use nearest-rank P50/P95/P99 and maximum, with raw times retained. Quantiles are separate diagnostics. They cannot be summed to infer frame time or used as a universal latency guarantee.
