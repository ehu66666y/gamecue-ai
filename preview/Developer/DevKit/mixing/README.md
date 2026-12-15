# Night Mix

[简体中文](README.zh-CN.md) · [Scene](../Godot/samples/night_mix.tscn) · [Recorded checks](report.json)

Run a silent soundcheck in about 30 seconds. Move the five faders to their gold marks. Bass and rain already match. The meter animation is visual only. This scene never records audio, plays sound, changes system volume, saves input or contacts a service.

## Play a take

1. Press **English** if needed. Click **Raise the piano.** or type it and press Enter. The outline shows the proposed move from 40 to 60. The fader stays at 40.
2. Before applying, try **Lower it.** followed by **No, the drums.** The console keeps the reference to the piano, then switches to the drums. Only the last proposal remains. Press **Apply change** to move the drums from 60 to 40.
3. Try **Review undo**. The second outline points back to 60. Press **Restore level** to write it back, or **Esc** to dismiss.
4. For a clean take, press **Restart**. Preview and apply **Raise the piano.**, **Lower the drums.** and **Mute the voice.** The two radio towers light up when all five channels match.

You can also tap a channel to preview a cue. Raising or lowering moves by 20, mute sets 0. The **Lock** switch revokes access immediately. Typing retires pending work and the old button. Immediately after a verified change, “undo” or “undo the last change” can open a fresh review. Other input drops that opportunity. No text authorizes restoration. The original preview and any follow-ups share a 30-second window. A verified change gets its own 30-second undo window. The console drops pending work on focus loss, hiding or unload.

## Use in Godot 4.8

Keep the complete `Godot/addons` directory, including `gamecue_reader/speech.bin` and `undo_port.gd`. Copy these four files together into `res://samples/`.

- [night_mix.tscn](../Godot/samples/night_mix.tscn) and [night_mix.gd](../Godot/samples/night_mix.gd) provide the controls.
- [night_mix_board.gd](../Godot/samples/night_mix_board.gd) binds the real `DialoguePort`, shared ledger and `UndoPort` to the in-memory mixer.
- [night_mix_skin.gd](../Godot/samples/night_mix_skin.gd) draws the instrument symbols, skyline, meters and fader previews.

Open the scene and press F6. Use a 1440 × 810 viewport with `canvas_items` stretch and `keep` aspect. Chinese is the default. Set `chinese_ui = false` for English. For an embedded demo, set `hosted = true` and connect `switch_requested`. The host owns F2. The clickable hint appears only in hosted mode.

For an isolated check, run `python mixing/check.py --engine "$GODOT_CONSOLE"` from the kit root. Pass an existing Godot console executable. Add `--frames new-folder --width 1440` to also run a real offscreen window with dummy audio and capture six frames. Optional widths are 960, 1280, 1440 and 1920. `--out result.json` writes a new report.
