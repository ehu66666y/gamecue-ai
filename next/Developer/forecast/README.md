# An extra flash to the east

[简体中文](README.zh-CN.md)

A lighthouse keeper can see the north and east beacons. The next sweep looks as expected in the north, but the east lamp flashes an extra time. A strong, localized discrepancy suggests a glance east. If both lamps change by similar amounts, there is no clear direction. If the sensor drops out, the host gets a directionless request for evidence.

`ObservationForecast` is an optional offline comparator for externally predicted and observed representations, including outputs from a JEPA-style predictor and its compatible target encoder. This package contains comparison code and synthetic examples. It ships, trains and runs no JEPA model. It has no world access, inference endpoint, camera, save or animation hooks. It sends no requests and leaves host confirmation unchanged.

## Try one sweep

For Unity or another C# host, copy [ObservationForecast.cs](runtime/ObservationForecast.cs). Use C# 8 and .NET Standard 2.1. Put `using LSM.GameAI.Cooperation;` at the top of the file and the following inside a method.

```csharp
var gate = new ObservationForecast(7, 2, 18, 2);
int view = ObservationForecast.NorthMask | ObservationForecast.EastMask;
var ticket = gate.Begin(7, 2, 10, view);
if (gate.Predict(ticket, 7, 2, 18, 10, new float[] { 1, 0, 0, 1 }))
{
    var hint = gate.Observe(ticket, 7, 2, 18, 11, 11, view, new float[] { 1, 0, 1, 0 });
    if (gate.Current(hint, 7, 2, 11, view))
        System.Console.WriteLine($"{hint.Response} {hint.Direction} {hint.Deviation}");
}
gate.Close();
```

For Godot 4.8, copy [observation_forecast.gd](runtime/observation_forecast.gd) to `res://`.

```gdscript
const Forecast := preload("res://observation_forecast.gd")

func sample() -> void:
    var gate := Forecast.new(7, 2, 18, 2)
    var view := Forecast.NORTH_MASK | Forecast.EAST_MASK
    var ticket := gate.begin(7, 2, 10, view)
    if gate.predict(ticket, 7, 2, 18, 10, PackedFloat32Array([1, 0, 0, 1])):
        var hint := gate.observe(ticket, 7, 2, 18, 11, 11, view, PackedFloat32Array([1, 0, 1, 0]))
        if gate.current(hint, 7, 2, 11, view):
            print(hint.response, " ", hint.direction, " ", hint.deviation)
    gate.close()
```

Both print `look 2 1000`. Change the actual vectors to `[2, 0, 0, 3]` for `wait 0 0`. For confirmed sensor loss at tick 11, pass visibility 0 and an empty array to `Observe`, then 0 to `Current`. The result is `ask 0 -1`. The [beacon fixtures](examples/beacons.tsv) cover eight situations. A dash denotes an empty array.

## Connect your predictor

Use one instance per user and actor. Call it on the game thread with a monotonic simulation clock. An external model may compute elsewhere. Read the host clock after dispatching its callback to the game thread. The host owns identity, observation times and permissions.

1. Construct with `user, actor, space, width, step=1, ttl=2, threshold=250, margin=50`. Use a positive user ID and actor slot 1–256. Assign a positive `space` ID to a specific encoder, predictor, sector convention and preprocessing pipeline. Use 0 for no model. Then `Ready` or `is_ready()` is false. Matching dimensions alone do not establish compatibility.
2. At tick `t`, call `Begin(user, actor, t, visible)` before feeding permitted observations to the external model. Keep the returned ticket in host callback state. Never serialize it, copy it or reconstruct it from a number. Each instance holds one ticket and accepts at most one start per tick. A new start on a later tick invalidates the previous ticket and hint.
3. Have the predictor estimate target representations for the original sectors at `Due = t + step`. Submit `Predict(ticket, user, actor, space, now, predicted)` strictly before `Due`. The gate accepts one prediction and copies its values so the host can reuse the buffer. Allow enough lead time for asynchronous work. Never relabel a late result with a newer ticket.
4. At `Due`, sample the actor's actual view and use the matching target encoder. Call `Observe(ticket, user, actor, space, sampled, now, visible, observed)` with `sampled == Due` and `Due <= now < Due + ttl`. The encoder can finish later than the sample. Use visibility 0 and an empty array only for a confirmed empty view or unavailable sensor. Missing model output, timeout and malformed input give no hint.
5. Before each use call `Current(hint, user, actor, now, visible)`. A changed mask, reversed clock or expiry invalidates the hint permanently. On cancellation, loss of permission, a retracted observation or changed camera mapping, call `Revoke(ticket, user, actor)` immediately, even if the mask is unchanged. On a user switch, reload, world or model change, call `Close()` and create a fresh instance. There is no background timer.

Both `step` and `ttl` range from 1 to 3600 ticks. Ticks including expiry must fit 0–2147483647. An invalid ticket or absent result is `null` in C# and `{}` in Godot. A foreign instance, user, actor or space cannot consume the rightful job. A malformed vector on the active submission discards that job. Tickets correlate local callbacks. Authenticate network identities and permissions in the host.

## Vectors and hints

Pack visible sectors in north, east, south, west order into a `float[]` or `PackedFloat32Array`. Mask bits are 1, 2, 4, 8. Hint directions are 1, 2, 3, 4. Mask 6 carries exactly two segments of `width` values, east then south. Omit invisible sectors entirely. Never split a global embedding containing hidden information into apparent directions. Skip directional hints when sectors cannot be grounded reliably. After camera movement the coordinate systems must still align.

Each segment has 2–4096 finite components of magnitude at most 1,000,000 and squared norm at least 10⁻¹². Only sectors visible in both samples compete. Deviation is `1000 × (1 − cosine similarity)` rounded to the nearest integer, from 0 to 2000. It ignores positive scale changes and gives no confidence estimate. Calibrate `threshold` and `margin`, each 1–2000, on your own development examples.

| Response and reason | Interpretation |
| --- | --- |
| `look / changed` | The highest deviation reaches the threshold and leads by at least the margin if another sector competes. Only a visible direction is returned. |
| `wait / matched` | Every original sector is covered and deviations stay below threshold. The current performance can continue. |
| `ask / ambiguous` | The strongest discrepancy reaches threshold but has too little separation from the runner-up. |
| `ask / partial` | No strong discrepancy in the overlap, with part of the original view missing. |
| `ask / lost` or `unseen` | Empty actual view or no overlap, respectively. Deviation is −1. |

Both `wait` and `ask` carry direction 0. Every hint is optional. An `ask` can suggest gathering more evidence within existing observation permissions. Comparison takes linear time. Each instance uses at most 64 KiB of prediction storage plus four doubles and small bookkeeping state. Resolution and revocation clear predictions.

## Pair with DevKit Attention

The optional examples are [BeaconDesk.cs](examples/BeaconDesk.cs) and [beacon_desk.gd](examples/beacon_desk.gd). For C#, include the DevKit's `ClueJournal.cs` and `Attention.cs` and call `GameCue.ForecastExample.BeaconDesk.Example()`. In Godot, preserve the DevKit `addons` path, put the example and comparator at `res://` and call `preload("res://beacon_desk.gd").example()`.

The result is `look,skip`. At tick 11 the host independently sees the east lamp and calls `desk.ObserveSight(11, 2, ClueJournal.East, 2)` or `desk.observe_sight(11, 2, Journal.EAST, 2)`. Keep the returned sequence and pass it with the current suggestion from `desk.Focus.Read` or `desk.focus.read` to `CanLook` or `can_look`. The desk remembers which local sequences it recorded as direct sight, up to the journal's capacity. A peer report can also say `look`. Its sequence and sequences recorded directly through `Focus` are ineligible.

The check also requires a current forecast, matching observation time and direction, and a live suggestion from this observer. Expiry or retraction suppresses the glance. Only call the sight method for a view the host actually verified for that actor. Never register a prediction or a peer report as direct sight. The game still decides whether to present an interruptible eye or head movement.

## Offline replay

Run from `Developer` with Python 3.10+ and its standard library. Omit either host argument for a single-runtime check. Optionally use `--kit` for a trusted DevKit copy and `--scratch` for temporary files. An optional `--out` path must be new.

```powershell
python -I -B -S forecast/check.py --engine "$godot" --dotnet (Get-Command dotnet).Source --out forecast-results.json
```

Godot 4.8 headless and .NET 10 loading the C# 8 .NET Standard 2.1 library matched line by line over 1,548 steps each. Coverage includes all 240 source/target mask pairs, cancellation, expiry, wrong users, foreign instances, reloads, corrupt data and actual Attention calls. Inputs were synthetic. The test did not run Unity Editor, model inference or rendered animation.
