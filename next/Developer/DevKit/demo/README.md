# Rain Lane · Umbrella counter

[简体中文](README.zh-CN.md)

Try the same sentence as the scene changes. The two umbrellas, lantern and tree all sit on one horizontal line. The counter runs offline and keeps its inventory in memory.

## Open the sample

- **Godot 4.8** — Copy `Godot/addons` and `Godot/samples` into a blank project. Open `samples/umbrella_counter.tscn` and press **F6**. For an exported build include `addons/gamecue_reader/speech.bin` in the non-resource export filter and retain the artwork in `samples`.
- **Unity 2022.3** — Copy `CSharp` into a blank project's `Assets`. Add **GameCue → Umbrella Counter** to an empty GameObject and press **Play**. Keep `GameCueLab.bytes` and `GameCueRainLane.png` under `Resources`. Assign a **Text Font** with Chinese glyphs if needed.

Switch languages with **ZH** or **EN**. A 960 × 620 window or larger works well. If you already use GameCue, try the standalone kit separately to avoid loading the runtime twice.

## Try four requests

| Action | Expected result |
| --- | --- |
| Press **Preview** with “Hand me the one nearest to it.” Choose **A Lantern**, then **Confirm umbrella**. | The red umbrella stays on the counter. Press **Hand over** to move it to your hand and verify delivery. |
| **Reset**, **Hide B**, **Preview**, then **Swap sides**. Press **Try old reply**. | The earlier preview is rejected. A fresh preview now indicates blue. |
| **Equal distance**, then **Preview**. | One marker sits between the umbrellas. Choose an umbrella yourself. Press **Esc** to cancel before delivery. |
| **Reset**, hide both markers and press **Preview**. | The counter asks for a visible reference. Show one to continue. |

The Chinese prompt is “递给我离它近的那一把”. Editing the line, changing language or scenery, losing focus and waiting 30 seconds retire the active request. **Try old reply** resubmits the exact previous choice, confirmation or delivery press to the port after a scene change. It never substitutes a new request.

## How it works

`UmbrellaCounter.cs` and `umbrella_world.gd` build a permitted `ReferenceFrame` from the same positions used to draw the street. Hidden markers contribute no label, alias, point or reference. Only umbrellas support delivery. `ReferencePort` issues a question or a preview. The UI retains the displayed view on button down. Only the final host callback removes an umbrella, assigns it to the player and checks both inventories.

From the unpacked kit, use Python 3.11+ with any installed hosts. Omit unused flags.

```powershell
python -I -B -S demo/check.py --engine $engine --editor $editor --dotnet $dotnet
```

The Godot check starts the scene headlessly, injects pointer and key events and checks control boundaries in three viewport sizes. The Windows Unity path compiles the component with Unity's own managed compiler and runs the counter logic on Mono. .NET 10 runs the portable C# tests. Check final rendering and font coverage in your target build.
