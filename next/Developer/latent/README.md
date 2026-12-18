# TideProbe · forecast the next sweep

[简体中文](README.zh-CN.md)

Two beacons are visible. Both rotate, but the eastern light jumps ahead. Can an observer notice the extra motion without learning a list of commands? Train a tiny predictor from normal sensor readings and compare its predictions with the next visible readings. Its sole output is an optional [ObservationForecast](../forecast/README.md) hint.

This is our structured simulation. It borrows latent prediction from [I-JEPA](https://arxiv.org/abs/2301.08243) and the idea of learning from temporal observations from [V-JEPA 2](https://arxiv.org/abs/2506.09985). No pretrained weights, video, camera input, robot policy, game control, network or GPU are involved.

## Run locally

From the directory containing `latent` and `forecast`, use Python 3.11+ with the standard library. Omit `--export` to keep everything in memory. Each export requires a **new** file. The default `learned` model occupies 42 bytes on disk.

```powershell
python -I -B -S latent/run.py --verify --export tide.bin
python -I -B -S latent/run.py --verify --model paired --export paired.bin
```

To replay in the actual runtimes, supply trusted executable paths. Either flag works alone. The optional check builds in a temporary directory, with package sources cleared. Override the parent with `--scratch DIR` or the comparator location with `--forecast DIR` pointing at its `runtime` directory.

```powershell
python -I -B -S latent/run.py --verify --dotnet (Get-Command dotnet).Source --godot "$godot"
```

## What learns

Each visible sector supplies four integer readings `[a+u, b+v, a-u, b-v]` plus independent jitter. The rotating signal is `(a,b)`. Glare `(u,v)` changes each tick. Only sectors observed at both ends yield training pairs. The encoder sees one sector at one tick. It gets no future mask, phase, event flag, scene ID or hidden reading.

In [tide.py](tide.py), a 2×4 context encoder W and 2×2 predictor P minimize half the mean squared distance between **PWx** and **Ty**. The lagged target T receives no gradient. Each of 80 full-batch steps orthonormalizes W, then moves T 10% toward W. Training uses second moments of the paired readings. The checks measure target variance, dependence between coordinates and training prediction error. `--verify` also checks all 12 online derivatives numerically, the reference model digest and held-out counts.

Deployment fuses PW and exports it with T as 16 signed Q12 integers. The little-endian file contains `TID1`, a 16-bit threshold, the two matrices in row order and a 32-bit FNV-1a checksum. The runtime checks size, version, checksum, coefficient bounds and rank. The checksum catches damage. Distribute the file through your trusted content pipeline.

## What the comparison found

The 32 training scenes gave 2,147 pairs. For each method we set the threshold one unit above the 99th percentile of maximum deviations in comparable sweeps from 16 separate normal scenes. All use a 25-point separation margin. Only the 48 held-out scenes inject sudden phase jumps. All methods get the same visible data and no history.

| Method | Threshold | Correct / 252 visible jumps | Misses (wrong direction included) | False alarms / 1,105 comparable quiet sweeps |
| --- | ---: | ---: | ---: | ---: |
| Learned | 44 | 249 | 3 (0 wrong) | 19 |
| Keep current target | 532 | 147 | 105 (3 wrong) | 15 |
| Four-channel ridge, same target | 44 | 249 | 3 (0 wrong) | 19 |
| Average sensor pairs, then ridge | 44 | 249 | 3 (0 wrong) | 14 |

**Use paired averaging when the sensor wiring is known in this simulation.** It matched the learned detector with fewer false alarms. The learned model illustrates what can be recovered without specifying the pairs. It showed no advantage over plain ridge here. Neither result establishes performance in a real game.

Of 1,536 transitions, 70 had no source and 109 more had no common sector. The 258 jumps outside the overlap are never positive targets. A comparable sweep with no visible jump counts as quiet even if an occluded light jumped. Replacing 1,674 hidden target readings left results unchanged. In 19 visible first-jump comparisons the future changed while the prediction stayed fixed.

Windows checks with Python 3.11.9, .NET 10 and Godot 4.8 matched 7,104 rows per engine across the four methods, including all 240 source/target mask pairs per method. Additional checks cover bad files, extra sectors, cancellation, stale callbacks, changed visibility and expiry. Unity Editor and mobile devices were not run.

## Connect one observer

Copy [TideProbe.cs](runtime/TideProbe.cs) and `ObservationForecast.cs` into a C# 8 / .NET Standard 2.1 project. Use `LSM.GameAI.Cooperation`. Supply the exported bytes from the host.

```csharp
var probe = new TideProbe(7, 2, bytes);
var ticket = probe.Begin(10, 3, new[] {1024,0,1024,0, 1024,0,1024,0});
var h = probe.Observe(ticket, 11, 11, 3, new[] {724,724,724,724, -724,724,-724,724});
if (probe.Current(h, 11, 3))
    System.Console.WriteLine($"{h.Response} {h.Direction} {h.Deviation}");
probe.Close();
```

For Godot 4.8, place [tide_probe.gd](runtime/tide_probe.gd) beside `observation_forecast.gd` in `res://`. Include `*.bin` in your export filter if loading from the project.

```gdscript
func sample(bytes: PackedByteArray) -> void:
    var probe := preload("res://tide_probe.gd").new(7, 2, bytes)
    var ticket := probe.begin(10, 3, PackedInt32Array([1024,0,1024,0, 1024,0,1024,0]))
    var y := PackedInt32Array([724,724,724,724, -724,724,-724,724])
    var h := probe.observe(ticket, 11, 11, 3, y)
    if probe.current(h, 11, 3):
        print(h.response, " ", h.direction, " ", h.deviation)
    probe.close()
```

With `tide.bin`, both print `look 2 996`. This is a discrepancy score, never a probability or an action. The host decides whether to display anything.

- Keep one instance per trusted user and actor. Check `Ready` or `is_ready()`. Run synchronously on the simulation thread. Use a fixed sector frame with mask bits 1, 2, 4, 8 for north, east, south, west. Pack four integers in [−4096,4096] per visible sector in that order. Omit all hidden sectors.
- Begin at tick t. Pass the **original ticket**, sample time t+1, current time, actual mask and packed readings to Observe. A confirmed lost view uses mask 0 and an empty array. A missing sample, invalid ticket or model error warrants silence. Invalid results are null or an empty dictionary.
- Call Current before every use. The hint expires at t+3. Revoke the ticket on cancellation, retraction or permission loss. Close and recreate on a change of user, actor, coordinate frame, model or world. The host remains responsible for identity and permissions.
- To adapt, change the simulator and split entire scenes **before** fitting. Replace the reference checks for the new domain. Recalibrate and measure misses, false alarms and occlusion invariance on fresh scenes before enabling any display.
