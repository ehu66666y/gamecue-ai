# A curator's raised finger

[简体中文](README.zh-CN.md) · [Integrate the gate](../Developer/tendency/README.md) · [Teach your own profile](../Developer/habits/README.md) · [Back to 1.0](../README.md)

The curator has found a map. Should a familiar movement accompany this line? First, the game excludes any gesture that would interfere with an interaction. Then it offers at most one candidate to a background language model. The motion layer samples a weight only if the reply still fits the scene. The player never waits for a gesture.

## What the local model did

The first [pilot](records14/pilot.json) had no character traits. All six opportunities passed without a gesture. For the [paired run](records14/profiles.json) we repeated that control and changed only the starting traits to `expressive` and `raises_finger_to_explain` for the second actor. Both actors start with empty memory. Later prompts naturally differ as each history grows.

| Beat | Permitted candidate | Without traits | With traits | Peak weight with traits |
| --- | --- | --- | --- | ---: |
| Correct the record | Raise finger | Still | Still | 0 |
| Notice a child | Raise finger | Still | Still | 0 |
| Explain the plan | Raise finger | Still | Raise finger | 0.626 |
| Enter the library | Touch cuff | Still | Touch cuff | 0.590 |
| Warn a crowd after reloading | Raise finger | Still | Still | 0 |
| Correct the record again | Raise finger | Still | Raise finger | 0.626 |
| Next line replaces this one | Raise finger | Interrupted | Interrupted | 0 |

The first and sixth rows use the same beat and tone. A tag did not force a gesture every time. The fourth row is also a useful warning. The model accepted a cuff adjustment in the library. Whether that is good direction is a creative judgment. A closed hand or an occupied sleeve should remove the candidate before inference.

**What is measured.** Qwen2.5-0.5B-Instruct Q4_K_M ran on a Windows CPU, with .NET 10, headless Godot 4.8 and Unity 2022.3 Mono. The same six lines were replayed on three hosts. All three returned the same choices and peak weights to four decimal places. Readiness across the six uninterrupted rows took 198–449 ms without traits and 226–433 ms with traits. These intervals include polling after submission and exclude worker loading. This ran alongside regression tests. Start during a known dialogue cue or skip the embellishment if the time left is short.

**What is simulated.** The fixture supplies fixed scores, not an accuracy test of a trained selector. The top-scoring head tilt lacks permission in every row. After approval, the existing 141-byte motion model produces an additive weight. Samples are 16 ms apart through 256 ms. A synthetic receipt represents the first visible contribution. Both recent and weekly state are exported after row four and imported into a fresh actor. The last input changes the line revision immediately after preparation. No older response can animate that line. No character is rendered here. These trials measure the protocol on one script, not realism, transfer accuracy, Play Mode performance or hardware safety.

## Reproduce it

From the repository root, choose fresh outputs. The first three commands require no external model.

```powershell
python -I -B -S -X utf8 next/build.py --out .artifacts/curator
python -I -B -S -X utf8 next/gesture/records.py
python -I -B -S -X utf8 next/gesture/check_gate.py --kit .artifacts/curator
```

The last command checks 265 selection cases and an interrupted conversation on .NET. Add `--engine $godot --editor $unity` for Godot and Unity's managed toolchain. On Windows x64, add `--worker $worker --out .artifacts/curator-run.json` to run both profiles against the verified local GameCueStory folder. This path accepts only the archived worker and asset manifest. No files are fetched. The archive checker pins observations. The live check accepts either a permitted gesture or stillness and rejects stale effects. [C# probe](HabitProbe.cs) · [GDScript probe](habit_probe.gd)
