# Lantern Lane

[简体中文](README.zh-CN.md) · [Artwork and model notices](NOTICE)

On a rainy evening, Ling finds a note inside a lost silver bell. Choose how she tells the visitor. Watch her right hand and the ledger. A local story model can suggest lifting one finger. A second, 141-byte model shapes the movement. The demo has written dialogue, animated expressions and no recorded speech.

## Play

In Godot 4.8, copy the kit's `Godot/addons` and `Godot/samples` into a blank project. Open `res://samples/lantern_shop.tscn` and press F6. A 1440 × 810 window is ideal. The stage also scales to 960 × 540 with letterboxing at other aspect ratios.

For story decisions use the trusted Windows x64 `GameCueStory` folder supplied with the matching build. Place it beside `project.godot` in the editor or beside the exported game's executable. Keep the whole folder intact. The sample checks the worker's pinned SHA-256. If the sidecar is missing or fails to load, its status appears in the ledger. Dialogue and the explicitly manual rehearsal remain available. The scene performs no downloads.

| Input | Result |
| --- | --- |
| 1–4 or click a line | Explain the bell, welcome a visitor, listen at the door or reveal a clue |
| Esc or Stop | Cancel queued work and cut the active pose to zero |
| Space | Rehearse the current line's pose manually, without a story request or memory entry |
| S / L | Save or load one local gesture history |
| R | Clear live history, keeping the saved file |
| M | Switch between Chinese (default) and English |

Try **1**, then **4** shortly after a lift. The ledger indicates when the host suppresses an immediate repeat. Press **R**, then **2** for a fresh quiet interaction. The story worker's actual choice determines each eligible result. The two cases can be compared without inventing a model answer when the host suppresses one. Memory shows the latest three entries and holds up to 16 decisions, including explicit choices to stay still.

## Bring your own local model

Open `lantern_shop.tscn` and select its root. Under **Optional Story Provider**, enable **Use Local Server** and enter the port and exact model ID from a trusted local service. Run with F6. You can also set `use_local_server`, `local_port` and `local_model` before adding the scene to the tree. Only a valid request can open a connection to `127.0.0.1`. Never take server settings from player input or saves.

The option is off by default. When enabled it replaces the bundled worker. Invalid settings, malformed replies and late answers leave the speaker at rest while dialogue continues. See the [response contract](../local_story/README.md) and [weekly history](../recollection/README.md). The model chooses between stillness and a finger lift. A local model shapes the pose every frame. The bundled worker was tested with real weights and the optional adapter with a protocol fixture.

## Follow the code

- `lantern_shop.gd` starts speech immediately. It sends bounded context markers through StoryAdvisor to the background CPU worker. It polls once per frame and holds early replies until the 910 ms accent. A reply at or after 2350 ms is discarded. The line lasts 4100 ms. The displayed milliseconds are worker time after a reply or elapsed waiting time while pending.
- Every line change, interruption, save, load and reset invalidates the old ticket and pose. The worker's job ID, the advisor's ticket identity and the player's revision are checked separately. The advisor enforces a 500 ms request interval, a 1.8 second decision interval and an 18 second repeat window. After that window, recent history is still available to the model.
- `lantern_actor.gd` rotates the forearm around its elbow and animates the wrist and three index joints. It reports a drawn pose only when its weight exceeds 0.024. A suggestion cut before the first visible frame earns no receipt. `lantern_ink.gd`, `lantern_art.gd` and `lantern_page.gd` draw the artwork and bilingual ledger directly in Godot.
- The only save slot is `user://gamecue-lantern-memory-v1.gcm`. Save writes a temporary sibling and then replaces the slot. Load checks length, ASCII, checksum and the world, actor and save identities before replacing live history. This local checksum detects damage. It does not authenticate an external save. Ages are relative to the last saved game tick. Time while the game is closed does not age the entries. No text, account identifiers, active pose or model replies are saved.

### Remembering a habit across visits

The ledger shows both recent decisions and a cumulative count covering up to eight active weeks. Only a drawn lift or deliberate stillness adds a receipt. Each beat and tone has separate totals. The count is unweighted. Older weeks have less influence on the summary sent to the model. Manual rehearsal, late suggestions and a lift interrupted before drawing add no lift receipts.

One save stores both histories. An older L1 save starts with no weekly counts. Loading replaces live state only if both sections are valid. Loading is always explicit. See [long-term gesture memory](../recollection/README.md).

## Audit with a real model

Run inside this `acting` directory with Python 3.10+, an installed Godot 4.8 Windows console executable and the matching `GameCueStory` directory. Set `$engine` and `$worker` to those two paths. Supply unused output directories.

```powershell
python -I -B -S check.py --engine $engine --worker $worker --out headless-audit
python -I -B -S check.py --engine $engine --worker $worker --gui --soak --out window-audit
```

The first run uses Godot's headless display. The second opens an offscreen OpenGL window, waits out a repeat interval, and saves nine viewport images plus `audit.json`. The OpenGL renderer draws the scene. Qwen inference uses the CPU. Both runs copy the scene to a disposable project and isolate its save folder. Use `--scratch` for an existing temporary parent directory.

The audit sends mouse and keyboard events into the scene, checks fresh-context raises and stillness against this specific model, recreates the scene and its worker, reloads a real save, and tests corrupt data, interrupted and late replies, missing workers and manual rehearsal. `input_us` measures input dispatch. `waiting_frames` counts frames that advanced before a reply. These four authored lines check integration. Generalization and naturalness need independent evaluation.
