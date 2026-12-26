# The Third Chime for Windows x64

[简体中文](README.zh-CN.md) · [Player guide](PLAY.md)

This exporter assembles a fresh Godot 4.8 release player from the **performance** version of The Third Chime in the 1.0 Developer kit. The scene, gestures, GCH1 profile and scripts come from the selected kit. The independent player adds a lantern seal, stable save locations, clickable hand control, an optional CPU review switch and a guarded launch check. It leaves the Developer directory intact.

## Build

Use Windows x64, Python 3.11+ with its standard library, the portable Godot 4.8 stable x64 editor pair and matching `windows_release_x86_64.exe`. Keep `Godot-LICENSE.txt` and `Godot-COPYRIGHT.txt` in the template's sibling `licenses` folder or pass `--licenses`. The [matching Windows x64 worker](../worker/README.md) and its `GameCueStory` folder are optional. No installer, external packaging tool or network access is needed.

From the repository root, set the four variables to your existing, trusted inputs. Give each build a new destination.

```powershell
python -X utf8 -I -B -S v1/chime/build.py --developer $developer --engine $godotConsole --template $windowsRelease --story $story --out $out --scratch $scratch --check --require-unicode-story
```

* `$developer` contains `SHA256SUMS.txt`, `performance`, `habits` and `DevKit`. Use the assembled 1.0 Developer package. `$godotConsole` points to `Godot_v4.8-stable_win64_console.exe`.
* Omit `--story` to build only **Local**. Adding it builds **Local** and **Story**. Local is self-contained. Story adds the 1.0 worker, model, CPU libraries and all notices, and starts in review mode. F2 switches modes while retaining confirmed history.
* Use a new temporary directory for `$scratch`. The exporter runs a private editor copy, generates the sample in a fresh folder, exports an unsigned executable with its resources embedded, and closes the temporary workspace.
* The archive, player guides, build metadata and per-file checksums contain no local build paths. The archive names use the Developer kit's version. Keep the two ZIPs, `SHA256SUMS.txt` and `packages.json` for distribution. The separate `checks` folder is local build evidence and can contain machine paths. Do not publish it unreviewed.

## Recheck an existing archive

Use a digest from a trusted build record. The check opens actual game windows, without controlling the desktop or sending OS-level keys. Allow the windows to finish before interacting with them.

```powershell
python -X utf8 -I -B -S v1/chime/verify.py --archive $archive --sha256 $expectedHash --out $newReportDir --scratch $scratch
```

The checker verifies the archive, file inventory, x64 executable, pinned engine version, and CPU distribution when present. The game receives Godot input events and records actual viewport frames after rendering. At 1440 × 810 it checks language switching, interrupted speech, hand occupation, visible nod and lift receipts, revocation during motion and saving. It clears the session, exits and starts a separate process at 960 × 540. That process loads the two receipts without replaying a motion or modifying the save. The checker uses a separate disposable profile with a marker file. The check branch requires both an explicit argument and that isolated profile.

Story cancels the first CPU request, checks the second real vote against the displayed outcome, then switches modes in both directions. Zero is a valid decision to stay still. After restoring the save, the checker moves a private extraction under a directory containing Chinese text and spaces. It repeats cancellation and voting there, captures `path-review.png`, switches to local habits and checks the gesture with no further requests. The save must stay byte-identical.

Review the JSON reports and PNGs under `checks/Local` and `checks/Story`. To require a working reviewer in a Chinese directory, add `--require-unicode-story` to the full build with `--story --check` or to the Story archive verification. This stricter check rejects the path notice even when the explicit local mode succeeds. The verifier checks displayed samples and save contents. It does not measure user preferences, guarantee performance on other hardware or test Windows signing.

## Input integrity

`integrity.py` pins the editor, release template, Godot notices, reviewed sample builder and matching 1.0 CPU distribution. The build reads only the needed sample inputs from the Developer ledger. A replacement reviewer requires a separate source review, new `WORKER` and `MANIFEST` pins here and the matching `SEAL` in the assembled `habits/play/sample/chime.gd`. Review `STORY_NOTICES` if the declarations changed. Refresh the Developer ledger, rerun the full launch check and update both PLAY guides with any change in path support. No editor, template, native library, model or built player belongs in this source directory.
