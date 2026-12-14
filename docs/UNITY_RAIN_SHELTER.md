# Rain Shelter · Unity 2022.3

[中文](UNITY_RAIN_SHELTER.zh-CN.md) · [Godot version](LOOKOUT.md) · [Perception API](PERCEPTION.md)

**New in 0.8** — Compare the player’s full view with Mei’s short list of usable items. This offline teaching scene is for games and simulated characters. Its small color selector and scripted actions use no model, network or physical device control.

## Open the shelter

1. In an empty test project with the GameCue package, choose **Tools → GameCue AI → Studio → Open Rain Shelter**. The direct menu **Tools → GameCue AI → Create perception playground** opens the same example.
2. Press **Play** and focus the **Game** view. The menu adds a separate unsaved scene, keeps your original scene active for editing and selects the existing shelter on repeat visits. All loaded scenes run in Play mode.
3. If the built-in Rain House is also loaded, use **Rain House** and **Rain Shelter** to switch between the two demos. Switching withdraws pending actions and keeps the rooms in memory. In Studio, **Select previous companion** restores the selection if a companion was assigned.

You can also add **GameCue AI → Perception Playground** to an empty object with its default transform. The component builds its own camera, deck, bamboo blind, umbrellas and chime at runtime. It releases them on disable. The camera and sensor use layer 30 without editing layer settings. Use an isolated scene if your game also uses that layer. For a custom pipeline, assign an unlit color shader to **Paint**. No extra input package is needed.

## Try it

1. The camera overlooks both stands. Mei hears a faint chime behind the blind. Her list of eligible targets is empty. A sound gives at most a rough direction, even with both umbrellas in sight.
2. **W** raises the blind. Press **P** with an empty field. Mei asks which umbrella you meant. **1** previews red and **2** previews blue. Press **C**, then **Esc** within 2.4 seconds. Both umbrellas stay closed.
3. Preview and confirm again. Press **X** before opening to replace the selected umbrella with a new one of the same color. The previous confirmation expires. Choose again, confirm and let the final check finish to see the canopy open.

| Control | Result |
| --- | --- |
| A / D / F | Step back to a silhouette, move closer, or turn around |
| L / H | Ring the chime, or revoke and restore permission |
| T / R | Skip ten seconds to expire a preview or confirmed request, or reset the shelter |
| Esc / 中文 | Cancel and clear the entry, or switch language |

The field accepts `red`, `blue`, `红伞`, `蓝伞` or a blank choice. Press **Enter** while typing. Editing the field or switching away from the application cancels the request. Memory fades within eight seconds. The ten-second lifetime starts at preview and includes the final check. The [host](../packages/com.lsm.gameai/Components/RainShelterSession.cs) resamples physics before preview, confirmation and opening, checking the same object, generation and permission each time.

## Verify

The managed [smoke test](../tests/unity/RainShelterSmoke.cs) uses the real session and cone with supplied blocker results. For Unity physics, copy [RainShelterEditorSmoke.cs](../tests/unity/RainShelterEditorSmoke.cs) into `Assets/Editor` of a disposable project with the package. Run a licensed editor from PowerShell.

```powershell
& $editor -batchmode -projectPath $testProject -executeMethod RainShelterEditorSmoke.Run -quit -logFile -
```

Look for `GAMECUE_RAIN_SHELTER_EDITOR` and a zero exit code. Check the buttons, audio and rendering in Play mode.
