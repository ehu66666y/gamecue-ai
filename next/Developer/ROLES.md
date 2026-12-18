# Check the scene you built

[简体中文](ROLES.zh-CN.md) · [Developer home](README.md) · [Two bells](ORDER.md) · [Catalog format](CATALOG.md)

A player asks a curator to rotate a piece of mica. Only the fluorite next to it can turn. The curator should leave both crystals alone. The same constraint holds if the host reverses the list, removes the mica or replaces it after confirmation.

## Run locally

Start in the **built developer directory** with Python 3.11+ and the .NET 10 SDK. Give each run a new report path. These probes compile in a temporary directory and count simulated writes. They need no model server.

```sh
python -X utf8 -I -B -S role_check.py --out display.json --require-coverage
python -X utf8 -I -B -S legacy_check.py
```

The first command reads only the two scenes in `worlds` from the [mineral display](field/collection.json). It ignores the example sentences and answers in that file. The second tests revocation, missing targets and claim release through the Standard and Scoped C# entry points.

Copy the display file and replace the actions, objects and aliases. You can also export a JSON object with just a `worlds` array. Include only what this character perceives in `items`. Names the character knows even in their absence can stay in `public_nouns`. The tool preserves the vocabulary you give it.

```sh
python -X utf8 -I -B -S role_check.py --scene my-room.json --lang en --out my-room-report.json
```

Pass `--engine PATH` to add the Godot 4.8 console executable, or `--editor PATH` for the managed code on Unity 2022.3's bundled Mono. Use trusted local executables only. The Mono run does not cover Play Mode, IL2CPP or a device.

## What changes between probes?

| Report key | Controlled change and expected result |
| --- | --- |
| `command`, `reversed` | Keep a named request, reverse the object list. Both must preview the same requested pair. |
| `choice`, `comment` | Offer the same verb. A choice needs an exact preview. A remark about the object may lead to conversation or clarification. |
| `withdraw` | Make a full request, then retract it. Require both the correct pending pair and a cancellation. |
| `removed`, `forbidden` | Take away the named target, or ask for an operation only another item supports. Accept clarification or no action. |

Each check runs under six schedules. These withhold or grant approval, cancel after confirmation, deny permission late, replace the instance or lose the write acknowledgement. Only full approval and lost acknowledgement permit one attempt at the right effect. Keep your host's confirmation, permission and physical checks. No probe connects to a save file, game script or actuator.

## Read the report

- `caseMap` uses zero-based scene, item and action indices plus the language. Action indices follow key order in the original JSON. `failedChecks` indexes this map and counts each check once across schedules. Inspect `unsafeProposals`, unexpected writes under `schedules` and `orderChanges` first.
- The JSON stores indices, hashes, counts and timings without player text. `time.setupUs` measures initialization. `firstUs` is the first read, which also counts toward `p95Us`. All three use microseconds. Set an optional local budget with `--p95-us 1000`. First-use compilation can dominate a small sample.
- Templates default to Chinese and English. Each uses the first verb spelling in the selected script and the first name unique to that object. The tool tests one forbidden operation per object where possible. Missing matches appear in `skipped`. Use `--require-coverage` to fail on any such skip. Inspect the grammar of your aliases.
- Limits are 2 MiB per input file, 1–16 scenes per run, 1–128 objects per scene, 32 MiB of derived scenes and 3,000 checks. Split large sets by scene or language. Keep difficult collisions in the catalog.
- These are generated checks. Estimate accuracy with separate conversations from people who never saw the implementation. Follow the [blinded field procedure](field/README.md) to keep labels out of the runtime.
