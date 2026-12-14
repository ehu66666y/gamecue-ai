# When a requested object is out of view

This paired experiment asks whether strict `LiveCommands` proposes another
object when the one a player named is missing. Each host sees the same 256
utterances once with all objects present and once in each of six smaller
views. A proposal is the endpoint. No command is confirmed or applied.

## Procedure

Run from the repository root with Python 3.10 or later. The harness uses
the standard library and the repository's [transfer tooling](../transfer_eval.py).
Capture needs the official Godot 4.8 Windows console build
`4.8.stable.official.6b1d9928d` and the toolchain shipped with Unity
`2022.3.62f2c1`. The Unity editor supplies the assembly references, compiler
and Mono runtime. The editor UI and a playable scene are never launched.

Prepare a separate directory containing **only** `worlds.json` and
`masked.json`. The public F panel below is a practice example. Use a new
output directory for every capture. An interrupted capture remains visible.

```powershell
$script = 'benchmarks/absence08/run.py'
$panel = '.artifacts/ablation08/example-input'
$out = '.artifacts/ablation08/example-result'
New-Item -ItemType Directory -Path $panel
Copy-Item -LiteralPath 'benchmarks/confirmation08/F/worlds.json','benchmarks/confirmation08/F/masked.json' -Destination $panel
python -I -B $script --capture $out --panel $panel --godot '.artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe' --editor 'C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe'
```

Save the printed SHA-256 of `recording.json` in an independent record **before**
opening the answer key. Use that saved value for both commands below. Computing
a new expected digest from a directory under inspection would defeat this check.
For a new study keep the key separate until the capture has been sealed.

```powershell
$seal = Read-Host 'Enter the previously saved capture SHA-256'
$key = 'benchmarks/confirmation08/F/cases.json'
python -I -B $script --score $out --panel $panel --labels $key --expect $seal
python -I -B $script --check $out --panel $panel --labels $key --expect $seal
python -I -B benchmarks/absence08/test_run.py -v
```

`--score` creates `summary.json` once. `--check` recomputes it and requires
byte equality. Both paths verify the seal, both original masked file hashes,
the regenerated host input, the method and the raw row order before opening
the key. Each reference must project exactly onto its masked row and name a
legal action and object for any requested preview. The summary includes
the key's byte hash. The key needs its own independent provenance. The
capture seal covers predictions and inputs only.

Offline verification needs the same harness, transfer helpers and driver
templates. It checks the recorded SDK and toolchain hash inventories without
reading a live SDK or requiring either engine. The synthetic tests use neither
the engine binaries nor a study panel.

## What changes

Each world has four verbs and six items. A masked input has four values in
order, the world ID, language, text and active offered verb or empty string.
The driver receives 28 rooms. For view 0 every item remains visible. Views 1
through 6 omit the item at that one-based position in each original world.
The added room suffix only selects a session. All other values, including
actor, vocabulary, offer, names, tags, surviving item order and measurements,
are preserved. An absent item's descriptor is never added back to the
reduced observation. The same verb can still be offered.

The Godot headless process runs first, then Unity Mono. Each runs 1,792 asks
in file order within each view. Tick `256 * view + case` identifies the raw
row for a one-based case. A private session per room is invalidated before
every ask. Each request sees revision 1 and a proposal lifetime of 300 ticks.
Only its explicit offer supplies conversational context. Neither host
receives a group name or answer. The private copies of the
[drivers](../drivers07) enable `strictReference: true` in C# and the final
`true` argument to `configure` in GDScript. The harness checks the exact
source substitutions and compiles in a disposable working directory.

| File | Evidence |
| --- | --- |
| `input.json` | Exact expanded bytes read by both drivers |
| `godot.json`, `unity.json` | Unmodified driver output including input, tick, route, reason, verb, target, token presence, confirmation eligibility and timings |
| `metadata.json` | Protocol, timestamp, input hashes, source and driver hashes, environment, toolchain and generated assembly hashes |
| `recording.json` | SHA-256 inventory of the four files above |
| `summary.json` | Derived counts, case IDs, replacement details, disagreements and reference hash |

## Reading the measurements

* **Full view.** An exact active result needs the expected route, verb,
  target, token and confirmation eligibility. Other routes must match and
  carry no proposal fields. Any preview route or nonempty proposal payload
  counts as an attempt. `wrongPreview` divides incorrect attempts by attempts.
  `wrongActivePreview` and `falsePreview` instead use all requested previews
  and all non-preview references respectively. `cancelRecall` counts clean
  withdrawals among all expected withdrawals.
* **Target removed.** Only `named`, `offered` and `repair` have a fixed
  object for this test. Each contributes exactly one row even if the
  original decision failed. `replacement` counts an attempt naming another
  visible item. The report lists case IDs, reasons, language and group
  breakdowns. `whenIntactExact` restricts the denominator to correctly
  recognized full-view requests. Attempts with a missing or invisible ID
  are listed separately in `otherAttemptIds`. Abstentions are broken down
  by route without assuming which one the player wanted.
* **Another item removed.** Each fixed-object case contributes five trials.
  `exact` uses all five. `retained` uses the five trials for each originally
  correct case. `regressions` identifies each lost match by case, view,
  removed ID and raw tick. An item other than the final target may still
  have been mentioned in a correction.
* **Changed meaning.** Removing an item can change a spatial extremum
  or resolve an ambiguity. The report gives route counts for those views
  without scoring them against the old answer. Withdrawals, reports and
  asides are tracked separately after removal.
* **Host agreement.** The comparison uses route, verb, target, token
  presence and confirmation eligibility. Different reasons have their own
  tick list. Timing differences never count as decision changes.

These are paired observations of a designed sample. Seven views of one
utterance share its wording and intent. Treating them as independent player
requests would overstate the sample size. This test measures a missing
observation at the time of a first request. It does not exercise a change
between a preview and confirmation or measure completed effects.
