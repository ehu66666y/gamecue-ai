# Does changing the data layout change the answer?

[中文](README.zh-CN.md)

Run the same requests against controlled changes to a character’s permitted observations. This check uses only the kit’s local reader probe. It never calls confirm or settle. It does not run a game or certify host effects.

## Run offline

Use Python 3.11+ and a **trusted unpacked kit**. The kit path selects executable code, including `run.py` and the host probes. Scene JSON supplies data only. From the repository root, point `$kit` at your copy. Each engine flag takes a local executable path.

```powershell
python -I -B -S preview/Developer/DevKit/perturb/selftest.py --kit $kit
python -I -B -S preview/Developer/DevKit/perturb/check.py --kit $kit --scene mine.json --engine $engine --editor $editor --report first.json
```

If this folder is already in an unpacked kit, run from the kit root. You can also copy the entire `perturb` folder next to `run.py`.

```powershell
python -I -B -S perturb/selftest.py
python -I -B -S perturb/check.py --engine $engine
python -I -B -S perturb/check.py --scene mine.json --dotnet $dotnet --engine $engine --editor $editor
```

Without a scene argument, the checker reads `lesson.json`. Select any combination of Godot 4.8 console, Unity 2022.3 on Windows (compiler and Mono only) and .NET 10 SDK. With no host flags the checker uses `dotnet` on PATH. Temporary local projects contain raw input. Use `--scratch` to choose an existing parent folder. Keep real secrets out of fixtures and public vocabulary.

## How to read the result

Start with a copy of `lesson.json`. Each world contains only one actor’s current local observation. Each case starts with world ID, language tag, the whole line and an offered verb ID or an empty string. Append the expected route, verb and target to score the baseline. Only a labelled `preview` identifies a target to remove and a verb to revoke. The driver receives only the original four fields with an internal scene key. Never add hidden objects or new public words to make a test pass.

| Rule | Required property |
| --- | --- |
| `label` | The original route, verb and target agree with the supplied answer. Unlabelled lines still exercise structural checks. |
| `turn_order` | Reversing independent requests within a batch leaves each decision unchanged. This can catch leaked state. |
| `item_order` | Reversing the actor’s visible array leaves the decision unchanged. Actual distances, alignment and coordinates stay fixed. |
| `rename_ids` | Rename every item with a disjoint ID in reverse lexical rank. After inverting that map, the same target, verb, route and receipt eligibility must return. |
| `missing_named` | Remove a labelled target named once by a unique public noun. No preview is allowed, even of a shorter name. Clarification, cancellation or no action can all be safe. |
| `missing_open` | Without that lexical evidence, removing a target may change the meaning. The nearest remaining object can legitimately win. Count changed decisions and remaining previews. Only the ordinary permission and receipt rules apply. |
| `revoke_verb` | Remove the labelled verb from every observed item. Drop items with no remaining permissions. The revoked verb cannot return. Another permitted action is counted for review. |
| `empty_frame` | With no permitted items there can be no preview. |
| `preview_contract` | Every reply must use the expected preview-only schema. Tokens and confirmation eligibility belong exclusively to a permitted preview. An execution state or new effect field fails the check. |
| `host_parity` | Additional hosts agree with the first on the same request and observation. Timing and explanatory wording are excluded. |

Selection uses the longest literal label, alias or public term, with normalized spaces, case and ASCII word boundaries. Exactly one mention must match a public term owned only by the labelled target. The selector records lexical evidence. It cannot infer player intent. `removalSelection` records why other examples use the open rule. A rule with no applicable cases is omitted. Recheck coverage before trusting a green report. Large scenes are split into batches to bound duplicated data.

## CI and diagnosis

The single JSON result on stdout uses schema `gamecue.perturb.v1`. Optional `--report` writes the same JSON to a **new file**. No lines, scene IDs, entity IDs, vocabulary, raw engine logs or timings are included. For each host, inspect `rules`, failure `codes` and up to 12 examples with **one-based original case indices**. One input can fail more than one relation. `changed` and `previews` are observations. A failed rule increments `failed`. The kit itself can reject invalid output before an index becomes available.

- Exit **0** means all applicable checks passed.
- Exit **1** means a label, invariance or host contract check failed.
- Exit **2** means setup, input, host execution or report creation failed. The short error code deliberately excludes raw exception text.

The self-test uses the kit’s dataset adapter and synthetic rows without an engine. It verifies legal changes of meaning and injects 13 faults, including a substituted target, a stale token and an unexpected effect field. For actual reservation, stop and settlement behavior, use the separate entry checks. A passing metamorphic test does not measure general language accuracy.
