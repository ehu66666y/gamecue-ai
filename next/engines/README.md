# Add GameCue AI 0.9.7 to your project

[简体中文](README.zh-CN.md) · [Swap a model](https://github.com/ehu66666y/gamecue-ai/blob/v0.9.7/next/Developer/ADAPT.md) · [Check a custom scene](https://github.com/ehu66666y/gamecue-ai/blob/v0.9.7/next/Developer/ROLES.md)

[Godot add-on](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-Godot-0.9.7.zip) · [Godot sample project](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-Godot-Example-0.9.7.zip) · [Unity package](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/com.lsm.gameai-0.9.7.tgz) · [SHA-256 checksums](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/SHA256SUMS.txt)

Start with a blank project or a copy. Both engines use the same local command classifier. Choose one package for your engine. Check for an older 0.8 installation, a second LSM.GameAI assembly or manually copied scripts before upgrading. Avoid duplicate runtime files. The 0.8 tools and older samples have a separate [compatibility archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-compatibility.zip).

## Godot 4.8

- **Try it first.** Extract the Example ZIP to an empty directory, import its `project.godot` and press F5 for the studio. For a smaller exercise, open `samples/gamecue_desk.tscn` and press F6.
- **Bring it to an existing project.** The other Godot ZIP contains only `addons/gamecue_ai` and `addons/gamecue_reader`. Copy both into the project's `addons` folder. There is no editor plugin to enable and no project settings file to overwrite. To try Stock Desk, copy the example's `samples` folder too, after checking for local conflicts.
- When exporting your game, include `addons/gamecue_reader/speech.bin` in the non-resource export filter. Test the opening request and stop again in the exported game.

## Unity 2022.3

1. In Package Manager, choose **+ → Add package from tarball** and select the downloaded `.tgz`. Keep the archive out of Assets.
2. On the GameCue AI Samples tab, import **GameCue scenes**. In a blank scene create an empty GameObject, add **GameCue → Stock Desk** and enter Play Mode. The default model is GameCueLab in Resources. For Chinese UI, assign a font with Chinese glyphs.
3. If you use your own assembly definition, add a reference to `LSM.GameAI`. Check for duplicate Resources assets with the same model name.

## Try a near miss and a withdrawal

In Stock Desk, enter “Label the spool rack.” While the rack is hidden, the character must leave the spool alone. Reveal the rack and preview again. Step 1 reserves the item. Press Esc and check that step 2 cannot commit. Preview, confirm and apply again. Only the rack should change, exactly once. Repeat this exercise with two easily confused objects from your own scene.

This is a deliberately small teaching example. Your game still checks permissions, object generations, expiry and player takeover. Validate local observations, gesture habits and optional reference review inside your host. Basic interaction runs offline. The packages carry no cloud credentials, generative weights or native inference workers.

## Give a companion a reason to look again

Both engine packages include `TideProbe` and `ObservationForecast`. In the repository's `next/Developer` folder, run `python -I -B -S latent/run.py --verify --model paired --export tide.bin`. Pass the resulting bytes to each observer. Load `res://addons/gamecue_reader/tide_probe.gd` in Godot or use `LSM.GameAI.Cooperation.TideProbe` in Unity. To use a Unity `TextAsset`, rename the file to `tide.bytes` before importing it and read `TextAsset.bytes`.

In the [beacon example](https://github.com/ehu66666y/gamecue-ai/blob/v0.9.7/next/Developer/latent/README.md), the observer sees only some of the lights. Supply the visible directions and readings, then check the change when a new sample actually arrives. The game can have the companion look again. Occlusion keeps hidden events out of the observation. The tiny fit assumes the example's sensor layout. Test the relationships between your own sensors before using this in another setting.

## Build from source

From the repository root, use Python 3.11 or later. Choose fresh directories for the first two commands. The last command recreates and compares the archives byte for byte in the same environment.

```sh
python -I -B -S -X utf8 next/build.py --out .artifacts/edge10
python -I -B -S -X utf8 next/export_engines.py --kit .artifacts/edge10 --out .artifacts/engines
python -I -B -S -X utf8 next/export_engines.py --kit .artifacts/edge10 --out .artifacts/engines --check
```

For another new output directory, run `python -I -B -S -X utf8 next/test_engines.py --kit .artifacts/edge10 --out .artifacts/engine-check`. This executes the bilingual desk logic with .NET 10. Add `--engine` and the path to Godot 4.8 for a blank project, all five scenes and a GDScript check. On Windows, add `--editor` and the path to Unity 2022.3 to compile every sample and test managed behavior under Mono. This does not start the Unity Editor or verify a Package Manager import, Play Mode or a target device.

LSM · Apache-2.0. AI assisted with test workflow improvements, illustrations and portions of the code.
