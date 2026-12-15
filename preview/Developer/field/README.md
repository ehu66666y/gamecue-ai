# Evaluate your own game

[简体中文](README.zh-CN.md) · [Changing a model](../DevKit/SWAP.md) · [First turns](collection.json) · [Two turns](episodes.json)

Work on a copy of a scene. Keep the original kit intact. If you changed only story inference or motion weights, start with the relevant [component check](../DevKit/SWAP.md). This procedure evaluates the bundled local command reader and a simulated host. No training is required.

## Choose one question

| Question | Data | What gets measured |
| --- | --- | --- |
| Will the actor pick the right object on a different map? | `field/collection.json` has 32 cases. Two crystals in a display share a name. Only one remains on the tray. | `field.py` stops at a suggestion. Compare the route, action and target. Inspect recall on requests, false proposals and missed withdrawals separately. |
| What happens if a player asks to wrap a fox mug and then says “weigh it instead”? | `field/episodes.json` has 87 exchanges. The expected initial pairs in `seeds` stay private. | `trials.py` checks both turns. It also simulates 16 schedules for permission, interruption, delay, expiration and repeated delivery. One exchange still counts once. |

Both examples were used in development. For an acceptance run choose new maps and phrasing. Have a different person keep the original labeled file and key. The runner gets only `public.json`. It still contains utterances and state, so keep it local. Record the first output digest before returning the answer key. Hashes can detect changes. They cannot establish the independence of the author and runner.

## From the extracted developer folder

Use Python 3.11+ and the .NET 10 SDK. This PowerShell example runs two turns. Use fresh paths each time. To check first turns, choose `field.py`, `field/collection.json` and new output paths.

```powershell
Copy-Item -LiteralPath field/episodes.json -Destination my-level.json
$tool = 'trials.py'
python -I -B -S $tool prepare --scene my-level.json --hosts dotnet --accuracy 95 --p95-us 1000 --out test-01
if ($LASTEXITCODE -ne 0) { throw 'Check the inputs' }
$seal = python -I -B -S $tool capture --public test-01/public.json --out test-01/output.json
if ($LASTEXITCODE -ne 0) { throw 'Capture failed' }
$seal
python -I -B -S $tool score --public test-01/public.json --private test-01/private.json --results test-01/output.json --seal $seal --out test-01/score.json
```

For all three hosts set `--hosts dotnet godot unity` at preparation, then supply `--engine` with the Godot 4.8 console executable and `--editor` with Unity 2022.3's Unity.exe at capture. Unity checks use its compiler and Mono only. Add `--require-pass` to score for a nonzero exit if a gate fails. For first turns only, run `warmup.py` with the same inputs as scoring, omitting the subcommand, `--private` and `--require-pass`. Set a fresh `--out` and supply engine paths for the additional hosts. Record the comparison separately.

## Write a local test

A first-turn row holds the scene ID, language, current line, offered action or empty string, expected route, action ID, target ID and optional group. For two turns, leave the fourth entry blank and insert the initial utterance at position five. Provide its expected ID pair in the matching row of `seeds`. The current line stays in the third position. Supply both IDs for `preview`. Leave both empty for `none`, `clarify` and `cancel`.

Each action needs 1 to 64 phrases of at most 64 UTF-16 units. Limits per scene are 128 actions, 16 forms of address and 128 perceived objects. Include only authorized observations. Let two objects share a name. Test an exact name, a modifier alone, negation, reports, a change of target or action, a sudden stop and a vanished target. A custom reader needs its own manifest and evaluation.

## Before shipping

Read `falsePreviews`, `wrongPair` and `missedStops` under `counts`. For dialogue check `bothCorrect`, `leadMisses` and `latestMisses`. `wrongInitialPairs` lists distinct exchanges with a misdirected initial preview. Even a corrected reply cannot clear this safety failure. Indices start at zero. In `schedules`, `unintended` measures errors under the simulated approval policy. `withoutAuthority` detects bypasses of host authority. Keep the two distinct. Time the actual first frame, loading, animation, inventory and save path separately from reader calls. Agreement across hosts does not increase the number of samples. Confine blanket consent to a disposable test harness.
