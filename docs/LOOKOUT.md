# Rain Shelter · Godot 4.8

[中文](LOOKOUT.zh-CN.md) · [Unity version](UNITY_RAIN_SHELTER.md) · [Perception API](PERCEPTION.md) · [Godot scene](../godot/demo/lookout.tscn)

**New in 0.8** — Compare your view of the whole shelter with what Mei can actually use. This offline teaching scene is for games and simulated characters. A local script drives Mei without a model or service. The demo controls no physical equipment.

## Try it in a minute

Open the `godot` project, press **F5** and choose **Rain Shelter** at the top of Rain House. **To cabin** returns to the same room, draft and conversation policy. Switching rooms cancels pending actions and leaves save files untouched.

1. The red umbrella is in the cutaway. Check **Mei’s senses** below it. The bamboo screen blocks her view, the first chime has no direction and **Targets** reads **0**.
2. Press **W** and wait for the screen to rise. **P** previews opening the red umbrella. **C** confirms. Press **Esc** within 2.4 seconds. The receipt says **Stopped** and the umbrella stays closed.
3. Press **P**, then **C** again. This time wait for the final check. The umbrella opens once and disappears from the eligible list.

For a standalone run, open `demo/lookout.tscn` and press **F6** or run this from the repository root.

```sh
godot --path godot res://demo/lookout.tscn -- --en
```

## Change the evidence

Press **R** to start over. **Last sound** shows the last bell strike. It supplies at most a rough direction and never identifies a target. Only ringing the bell submits a new pulse.

| Try | What to watch |
| --- | --- |
| **L** with the screen down, then up | The blocker halves the sound and hides its direction. Even with an umbrella in sight, the sound never identifies its source. |
| **A / D** or **← / →** | Step left from the start with the screen up. The distant shape loses its name below 70. Approach again to see it clearly. |
| **F** after seeing the umbrella | The target disappears. A direction and fading confidence can remain for eight seconds. Memory cannot open a preview. |
| **X** after **P** or **C** | A different umbrella takes the same public ID. The old generation cannot authorize the replacement. |
| **H** twice | Revoke and restore access. Each change starts a fresh revision. The blue bag stays private even at close range. |
| **T** after **P** or **C** | Advance ten seconds. The original preview expires and the umbrella stays closed. |

The host runs ten ticks per second. The ten-second lifetime starts at preview and includes the final check. A late confirmation can expire before opening. Losing window focus withdraws the request.

[The room host](../godot/demo/lookout_room.gd) passes permitted smart points to the 2D sensor in the physics step. The screen uses collision layer 10. The eye has a 25° cone and 600 units of range. Only current `frame.items` reach `interaction.gd`. Both confirmation and settlement repeat the scan and check the same instance, generation, position and permission. Only the verified effect callback opens the umbrella.

### Reproduce the checks

```sh
godot --headless --fixed-fps 60 --path godot --script res://tests/lookout.gd --quit-after 5800
godot --fixed-fps 60 --path godot --script res://tests/lookout_capture.gd -- --en --lookout-output=/absolute/existing/directory
```

Require the `GAMECUE_LOOKOUT` JSON line with `"failures":0` and a clean exit. The second command is optional. It needs a graphical renderer and a fresh, existing output directory. It writes seven `lookout-en-*.png` files and refuses to overwrite prior images. Use `--zh` for Chinese.
