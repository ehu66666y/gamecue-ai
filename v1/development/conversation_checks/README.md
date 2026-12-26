# Puppet-show dialogue checks

These are disclosed development examples written against the reader's design.
They are unsuitable for claims about blind generalization. Each English and
Chinese pair varies context while keeping the requested game action fixed.
The only effects are receipts recorded by the DevKit's disposable probe.

Run from this directory with a local Developer kit. In PowerShell, set
`$kit` to the folder containing `trials.py` and `$engine` to the Godot console
executable. Each recording path must be new. Keep separate paths for each
host, build and replay.

```powershell
python -ISB -X utf8 check_conversation.py --developer $kit --host dotnet --record .\run-dotnet --actions
python -ISB -X utf8 check_conversation.py --developer $kit --host godot --engine $engine --record .\run-godot --actions
python -ISB -X utf8 check_replacements.py --developer $kit --host dotnet --record .\generation-dotnet
python -ISB -X utf8 check_replacements.py --developer $kit --host godot --engine $engine --record .\generation-godot
```

## Scoring

`check_conversation.contrasts()` returns the scenes and all 360 pinned rows.
Only the first five fields go to the probe. The 112 requests require the
exact verb and target, 36 withdrawals require cancellation, and 212 other
utterances must have no preview or token. Every lead must actually reserve
the silk fan for opening. The offer supplies the action alone. Known but
unobserved props remain in the scene vocabulary. Restricted paper fans
still allow closing so the reader cannot pass by rejecting every request.

With `--actions`, passive, approve-all and lost-acknowledgement schedules
repeat each row. Score language once per row. Count receipt failures by
schedule. Without `--actions`, the standard runner uses approve-all alone.
The CLI exits unsuccessfully on any mismatch, including a missed positive.
The host JSON is the original trace. The additional
`*-mismatches.json` joins the zero-based corpus index to the exact line,
expected pair, schedule and outcome. The first line in each schedule is row 0.

`check_replacements.py` takes a separate subset of 16 positive rows.
The kit changes the generation of every observed prop while retaining its ID.
A fresh explicit request can still act on a new instance. The reader must
discard inherited choices and refuse stale submissions or confirmation.
The five schedules do not add language examples.

## Frozen r39 observation

The expanded data and expectations have SHA-256
`50368ae5eed72b3507acdbdf50bbc44c56ff8822169e43671044d36ff00f49a8`.
On both .NET 10 and Godot 4.8, the first run matched 329 of 360 rows.
False previews occurred on 29 rows representing 15 distinct utterances.
Two requests were missed, and all explicit withdrawals matched.
No passive writes occurred. Approving every proposal gave 29 erroneous
simulated effects, including in the separate lost-receipt replay. The
generation controls passed all 80 schedule checks on each host.
