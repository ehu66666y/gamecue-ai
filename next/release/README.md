# GameCue AI 0.9.7 verification

[简体中文](README.zh-CN.md) · [Integration](../README.md) · [First blind run](../TESTING.md) · [Replay receipt](receipt.json) · [Download captures and offline charts](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-evidence.zip)

“Lock the tandem. Actually, don't lock it. Just wipe the seat.” The reader checks the full correction, retires the lock suggestion and verifies the new action and its target. A changed referent or two almost tied positions can leave the choice open. **Show both the action and the object, then recheck permission, generation and scene after confirmation.**

## What did the repair change?

| Run | Exact | Withdrawals | Wrong proposals | Purpose |
| --- | ---: | ---: | ---: | --- |
| First, blind, before repair | 656/704 | 111/112 | 2 | Evaluate the original reader in new scenes |
| 0.9.7, the same inputs | 676/704 | 112/112 | 0 | Check the fixes against known failures |

Independent AI sessions authored two bilingual panels of four scenes each. They were sealed before the first predictions. The repairs used the disclosed errors, so **96.02% is a regression result**. The inputs are synthetic and cannot estimate performance with your players. The original 1.0 criteria and first-run measurements remain unchanged.

- 491/512 opening lines and 185/192 follow-ups matched. Of 384 requested actions, 358 had the right verb and object and 26 were missed. None of the remaining 320 inputs prompted action. One remark and one ambiguous request were classified as cancellations. All 112 withdrawals are included in the 320.
- Additional checks cover [88 edits](amend.json), [414 vetoes and permissions](edge.json), [130 remarks or clarifications](choice.json), [324 pronoun and punctuation variants](pronoun.json), and [80 spatial boundaries](axis.json). All 1,036 assertions passed. For 822 of these we require only that no action or confirmation token is offered. The other 214 require an exact route, action and object.
- Each host ran the same 1,740 cases under 16 schedules. These separate understanding from authority by exercising denial, expiry, withdrawal, replacement and repeated confirmation. Each host ran 27,840 trials. Approval and lost acknowledgement generated 460 simulated writes each. All other schedules wrote nothing. All non-timing fields matched across hosts. No unauthorized, duplicate or misdirected writes were observed. Repeated runs do not add independent examples.
- Another 61,891 historical inputs and 75,520 object removal controls produced the same non-timing results as before on each host. An independent stress run hit a .NET timeout once and still asked for clarification. The full rerun passed. See the [regression ledger](regression.json).

## Which time is measured?

| Windows x64, 704 known inputs | P50 | P95 | P99 |
| --- | ---: | ---: | ---: |
| .NET 10 | 0.124 ms | 0.329 ms | 0.673 ms |
| Godot 4.8 | 0.573 ms | 0.927 ms | 1.156 ms |
| Mono shipped with Unity 2022.3 | 0.204 ms | 0.576 ms | 0.821 ms |

Times are nearest-rank percentiles for the current input on the first passive schedule. They exclude import, scene loading, rendering, human confirmation and text generation. The deterministic replay disables .NET tiered compilation to reduce JIT variation. Player settings are unchanged. A separate Windows CPU run with Qwen2.5 0.5B recorded one windowed story response at 270 ms. The Unity check used its compiler and Mono. Editor import, phone hardware and real robots remain unverified.

## Reproduce

From a checkout, use Python 3.11+ and the .NET 10 SDK. Choose fresh output folders. The engine sees scenes and prompts only. Labels are used for scoring. Optionally pass `--engine` with a Godot 4.8 console executable or `--editor` with Unity 2022.3 Unity.exe on Windows.

```sh
python -I -B -S -X utf8 next/build.py --out .artifacts/gamecue097
python -I -B -S -X utf8 next/test_release.py --kit .artifacts/gamecue097/DevKit
python -I -B -S -X utf8 next/test_engines.py --kit .artifacts/gamecue097 --out .artifacts/engines097
```

Use the [original procedure](../TESTING.md) for historical replay. Run a [separate evaluation](../Developer/field/README.md) with your game, including late withdrawals, shared aliases and disappearing objects.
