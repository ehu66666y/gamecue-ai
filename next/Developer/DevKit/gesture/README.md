# Shape an index lift during speech

[简体中文](README.zh-CN.md) · [Training script](authoring/train.py) · [Data origin](NOTICE)

The host approves `index_raise` on an accented word. Give `GesturePlayer` five numbers describing the delivery and read one additive pose weight each frame. The bundled profile shapes the rise, hold and return. The game retains control of timing, eligibility, frequency and the rig.

Use one player per actor and pose channel on the game thread. Different profiles can drive a finger, brow or shoulder. Map each weight to an artist-authored range and give the channel a single writer. Never add the previous frame’s weight back in. Keep navigation, item use, hit detection and other gameplay state separate.

## Bind a pose

The kit installs `GesturePlayer.cs` and `GestureWeights.cs` in `CSharp/Runtime`, and `gesture_player.gd` and `gesture_weights.gd` in `Godot/addons/gamecue_reader`. In the source tree, both pairs live in `gesture/runtime`. No other GameCue component is required.

### Godot 4.8

In an active AnimationTree blend tree, feed the base animation and a neutral-relative finger pose into an Add2 node named `IndexRaise`. Connect its output. Here the neutral weight is 0 and the full authored pose is 1.

```gdscript
extends Node

const Gesture := preload("res://addons/gamecue_reader/gesture_player.gd")
const CHANNEL := "parameters/IndexRaise/add_amount"
@onready var tree: AnimationTree = $AnimationTree
var revision := 7
var finger := Gesture.new(revision, null, 17)

func approved_beat(sequence: int) -> bool:
    return finger.try_start(revision, sequence, Time.get_ticks_msec(),
        0.8, 0.6, 0.1, 0.7, 0.8)

func _process(_delta: float) -> void:
    tree.set(CHANNEL, finger.sample(revision, Time.get_ticks_msec()))

func cancel_pose() -> void:
    finger.stop()
    tree.set(CHANNEL, 0.0)
```

### Unity 2022.3 or C# 8

This adapter uses a dedicated blend shape authored from 0 to 100. Pass the same game clock to both methods. Call `Draw` after the base pose every frame, even on the final zero.

```csharp
using LSM.GameAI;
using UnityEngine;

public sealed class IndexRaise
{
    private readonly GesturePlayer finger = new GesturePlayer(7, seed: 17);

    public bool ApprovedBeat(int sequence, long nowMs) =>
        finger.TryStart(7, sequence, nowMs, .8f, .6f, .1f, .7f, .8f);

    public void Draw(SkinnedMeshRenderer mesh, int channel, long nowMs) =>
        mesh.SetBlendShapeWeight(channel, 100f * finger.Sample(7, nowMs));

    public void CancelPose(SkinnedMeshRenderer mesh, int channel)
    {
        finger.Stop();
        mesh.SetBlendShapeWeight(channel, 0f);
    }
}
```

### Host contract

- Start only after the host checks the current speaker, moment and permissions. Ignore late proposals. Keep the pose loop independent of any pending dialogue request. A successful start means the channel accepted a cue. Record a visible gesture only after the host actually displays it.
- Pass a nonnegative 32-bit revision and a strictly increasing positive 32-bit sequence. Supply nondecreasing integer milliseconds, including across resets. Choose a simulation clock if animation must pause with the game. An invalid start leaves the current motion and sequence intact. A valid replacement starts from the current weight.
- The five values in order are emphasis, pace, fatigue, familiarity and present vocal energy, each in [0, 1]. Higher pace means faster speech. Familiarity means how well the speaker knows the listener. The optional last argument `repeats` is the total pulse count, 1–3. Let the host choose sparingly.
- `Sample` / `sample` returns [0, 1]. A backward read returns zero without rewinding. A revision mismatch clears playback immediately. `Active` / `is_active()` tracks accepted playback until a sample retires it. The first valid sample may still be zero.
- `Release(revision, nowMs, 90)` / `release` eases back from the current value. A duration of 1–560 ms is valid. Additional calls during the fade cannot extend it. `Stop()` / `stop()` cuts immediately and retains the replay guard. Also write zero to the rig that tick. Invalidate pending decisions in the host.
- `Reset(newRevision)` / `reset` accepts only a higher revision, clears the pose and permits sequence 1 again. Update the revision passed to all calls. Recreate the player for a restarted clock.

## Train a delivery profile locally

Use Python 3.10+ with its standard library. Run from this `gesture` directory. Choose an unused output path.

```powershell
python -I -B -S authoring/train.py data/keyframes.csv --out quiet.bytes
python -I -B -S authoring/train.py data/train.csv --out index_raise.bytes
```

Copy either [summary rows](data/train.csv) or [sampled takes](data/keyframes.csv) to your own UTF-8 CSV. Retain the header and column order. Use decimal numbers with a period. Supply 8–512 demonstrations with at least eight distinct quantized input combinations and a file no larger than 1 MiB. Keep separate takes for evaluation. Use animation material you have permission to train on.

| Column | Meaning and limits |
| --- | --- |
| `emphasis,pace,fatigue,familiarity,energy` | Same [0, 1] inputs as the player |
| `nuance` | Within-context variation from 0 to 1. Use 0.5 for a typical delivery. Label restrained and expansive takes near opposite ends |
| `peak` | Maximum channel weight, 0.05–1 |
| `attack_ms,hold_ms,release_ms` | Whole milliseconds in 40–360, 0–480 and 60–560 respectively |
| `lean` | Curve bias from 0 to 1. At 0.5 both ramps use smoothstep. A higher value spends more time near the peak |

For sampled takes, use `take`, the six inputs, then `ms,weight` in place of the five outputs. Group 5–512 keys under each ID (1–64 ASCII letters, digits, underscores or hyphens). Keep inputs fixed within each take. Start at time and weight zero. Use increasing whole milliseconds, one monotone rise, explicit first and last peak keys for a hold, then one monotone descent to zero. Include at least one interior ramp key. Split double lifts and remove capture noise first. The importer reads the peak and durations, then minimizes squared ramp error over 101 lean values.

Load the result once when creating the actor. In Unity pass a packaged TextAsset’s `bytes` to `new GesturePlayer(revision, profile.bytes, 17)`. In Godot include the custom file in the export filter and use `Gesture.new(revision, FileAccess.get_file_as_bytes("res://quiet.bytes"), 17)`. Null selects the bundled model. Explicit empty, malformed or corrupted bytes yield `IsReady == false` / `is_ready() == false` and a neutral channel. The checksum detects damage. Distribute profiles from a trusted source.

## What the model learns

The trainer fits a six-input, eight-unit ReLU network with five readouts using 160 full-batch Adam updates. It quantizes 101 weights and biases to signed bytes at scale 64 and corrects mean output bias on the training rows. The 141-byte file holds an eight-byte version and shape header, 101 coefficients and a SHA-256 digest. The supplied profile has SHA-256 `86fe7338cf05efbdd0ca47cf53916d38abeeda549d59eef3fe678ba72267fd01`.

The host’s five inputs round to 8-bit units. The actor seed’s low 16 bits, sequence and pulse index deterministically generate the sixth input. Inference runs once per pulse. Per-frame sampling evaluates the predicted envelope on the host clock, so skipping a frame never replays the missed motion. No training, file reads, model service or random generator runs in the sample loop.

## Reproduce the checks

```powershell
python -I -B -S check.py
python -I -B -S check.py --engine $godot --editor $unity --dotnet (Get-Command dotnet).Source --out checks.json
```

The first command retrains both examples, compares both embedded constants byte for byte, checks malformed inputs and scores synthetic frames. The second also runs the selected installed hosts. Set `$godot` to the Godot 4.8 console executable and `$unity` to Unity 2022.3’s Unity.exe path. The test invokes Unity’s Roslyn compiler and Mono only. The .NET option uses SDK 10 and an empty package source list. Use `--scratch` to select an existing temporary directory.

The [generator](data/synthetic.py) uses separate seeds for 192 training and 96 held-out examples, with zero overlap of quantized contexts. At 0, 16, …, 1392 and 1400 ms, including the neutral tail, the model’s mean absolute weight error was **0.00501149** across 8,544 samples. A single fixed curve using the training median at each tick scored **0.05163423**. That is a 90.29% reduction on this public synthetic task. Both splits share a generating rule. The test measures curve fit. Human naturalness, cue timing and performance on another rig require separate checks.

Each selected host replays 18,566 operations against a Python reference, including all held-out samples, malformed weights, custom keyframes, interrupted fades, repeated pulses, replay, stale revisions and near-limit timestamps. The Godot test also checks Add2 parameter binding. These tests cover no imported rig, Unity Play Mode, IL2CPP or mobile build.

The [Apache 2.0 license](LICENSE) and [notice](NOTICE) cover the included AI-assisted source, synthetic data and trained profile.
