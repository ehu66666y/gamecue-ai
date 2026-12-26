# Should Ling raise her hand?

[简体中文](README.zh-CN.md) · [Godot 4.8](runtime/gesture_performance.gd) · [Unity / C# 8](runtime/GesturePerformance.cs) · [Plot, observation and tone](delivery/README.md)

The visitor shook the bell twice. Ling heard three rings. She might lift a finger to ask the visitor to listen again. If her right hand is occupied, the game can filter out that pose before asking the story model. If she picks something up mid-gesture, the finger returns to rest and her line continues.

**Start with local habits.** The habit scorer and the motion model run without a worker or a model service. Add story review if you want another check on each proposed gesture. In the small comparison below the CPU reviewer stopped several unwanted lifts and missed some useful ones.

## Play The Third Chime

Run these commands from the package's `Developer` directory with Python 3.11+ and its standard library. Set `$godot` to the Godot 4.8 console executable. Choose a new output directory. The builder reads the shipped samples and writes a separate project with its own save directory.

```powershell
$project = Join-Path $env:TEMP "Chime-Performance"
python -X utf8 -I -B -S performance/sample/build.py --engine godot --out $project
& $godot --path $project
```

* Press **1** and watch Ling's hand and the ledger as she stresses a word. Once the line ends, press **H** to occupy her hand, then **1** again. She speaks without lifting her finger. Press **4** to try a nod. **H** frees her hand. Try pressing **H** during the next line, just before the accent.
* **Space** advances, **Esc** interrupts and **M** switches languages. **S** saves the current line and history. **L** restores the save. **R** clears only this session and leaves the saved file intact. Include `samples/studio.gch` as a non-resource file when exporting.
* On Windows x64, set `$story` to the absolute path of a trusted stock `GameCueStory` folder and run `& $godot --path $project -- "--story=$story"`. Wait for the right page to show readiness. The sample pins the matching worker executable. Missing, busy, late or invalid reviews skip the gesture. There is no automatic download or switch to local acceptance.

## Connect a Unity 2022.3 character

```powershell
$sample = Join-Path $env:TEMP "Ferry-Performance"
python -X utf8 -I -B -S performance/sample/build.py --engine unity --out $sample
```

The new folder contains a standalone runtime, `GameCueFerry.cs`, `FerryMotion.cs` and `studio.txt`. Use C# 8 and .NET Standard 2.1. In a fresh project, copy the folder to `Assets/Ferry`. If you already have the SDK or Ferry sample, avoid duplicate types and put the new runtime classes in the same assembly as `LocalStoryWire`.

Add **GameCue → Ferry gestures** to the character's SkinnedMeshRenderer. Set Game View and Profile. Humanoid rigs can use the head and right proximal index bones. Assign both joints manually on other rigs. Check local rotation axes and angles against the bind pose. For local motion, enable **Local Only** before entering Play Mode. For review, pass a ready `StoryWorker` to `Begin`.

```csharp
// ferry is the scene's GameCueFerry. Start speech immediately. Increment revision for each line.
ferry.HandBusy = handBusy;
var frame = new LSM.GameAI.GestureDirection.Frame(ferry.Speaker, "pier",
    "moor", "explains_the_mooring_rule", "clear", revision, true, true);
var line = ferry.Begin(worker, frame,
    new GameCueSamples.FerryDelivery(.89f, .55f, .14f, .42f, .85f), 3750);
```

Update `ferry.HandBusy` on every change. Send new dialogue facts with `ferry.UpdateLine(line, newFrame)`. The component adds the pose in LateUpdate. Call `ferry.ConfirmVisible(line, renderedFrame, camera)` only from a host callback confirming the actual joint contributed to the game view. Use the ticket and frame captured for that draw. Occluded, hidden or undrawn poses receive no confirmation. Call `ferry.EndLine(line)` at line end and `ferry.Interrupt()` when leaving the scene.

## Use your own rig

Keep one `GesturePerformance` per world, save slot and actor on the game thread. The generated runtime includes all dependencies. The constructor follows `GestureRetention` with an optional final `Settings` argument. Review is the runtime default. The Third Chime explicitly chooses local mode unless launched with `--story`.

```gdscript
const Acting := preload("res://addons/gamecue_reader/gesture_performance.gd")
var policy := Acting.Settings.new()
policy.local_only = true
policy.seed = 29
var actor := Acting.new("canal", "slot3", "ling", ["index_raise", "small_nod"],
    ["explain/emphatic"], profile_text, true, ["expressive"], policy)
var frame := Acting.Frame.new("ling", "shop", "lost_property",
    "explain", "emphatic", revision, true, false)
var priority := {"index_raise": 0 if hand_busy else 900, "small_nod": 700}
var line := actor.begin(worker, now_ms, frame, priority, 3750, "three_rings")
```

1. Start the line and base animation immediately. Call `Begin` once with a fresh, increasing revision. The last frame flag `speaking=false` permits advance review. Set it to true at the accent. A line has at most one proposal and one submission. A null ticket means skip. Inspect `Status`, `Candidate`, `Gesture`, `Weight` and `Played` using snake_case in Godot.
2. Each frame, replace the channel weight, including zero. For example, call `actor.tick(line, now_ms, frame, pose_allowed, 0.89, 0.55, 0.14, 0.42, 0.85)`. Recheck permission for `actor.candidate`. The five unit inputs describe emphasis, pace, fatigue, familiarity and energy. You can append a pulse count of 1–3 and `witnessed_still`. The small motion model predicts amplitude, attack, hold, fall and bend once per pulse. Subsequent frames sample that curve.
3. Call `actor.confirm_visible(line, now_ms, frame, pose_allowed)` only after this exact sample contributed to a visible pose. Only the first positive receipt counts. Pass `witnessed_still=true` when resolving an explicit veto on a frame that actually showed the actor speaking. Proposals, timeouts and hidden poses add no receipts. Changed context or revoked permission interrupts the gesture. Finish with `end(line)` or `interrupt()`.
4. The host starts and closes its `StoryWorker`. A worker handles one request at a time and becomes available to another actor as soon as the reply is collected. The prompt contains allowlisted context markers, traits, a single choice, recent events, habit statistics and any matching weekly weights. Keep dialogue text, account data and secrets out of markers. The reviewer can only return 0 or 1. It cannot change the story, write saves or run gameplay actions. `ReviewChoice` is 0 for an explicit veto, 1 for approval and −1 when there was no valid vote, including local mode. The game retains final permission.

**Duplicate callbacks.** Keep the original ticket. An older revision, another actor or a repeated `Begin` returns null without replacing the current request or moving its clock. Revoking permission, dropping the candidate from the priority map, setting it to zero or changing the scene, plot, beat or tone for the current revision interrupts the pose. Use `Tick` for changes in speech and `End` when a line ends.

**Shared worker.** Upgrade `GesturePerformance` and `StoryWorker` together. The actor uses `PollJob` and `CancelJob` (`poll_job` and `cancel_job` in Godot) with its own request ID. If the host has already collected or cancelled that request, a late callback cannot take a newer actor's reply. The no-argument methods still apply to whichever job is current. Leave polling and cancellation to the actor during normal playback.

### Settings

| Field | Default | Effect |
|---|---:|---|
| LocalOnly | false | True skips the reviewer entirely. Settings are copied at construction |
| ReserveMs / MinimumMs | 650 / 120 | Subtract the pose reserve from the remaining line. Skip if less than the minimum remains. The budget to start is capped at 15 seconds |
| CooldownMs | 0 | Additional 0–60000 ms between confirmed uses of a pose. The 500 ms request and 1800 ms decision gaps still apply. Set the constructor's allowRepeat to true to relax the usual 18 second repeat guard |
| Strength / Soften | 1000 / 120 | Parts per thousand. Set strength to 1–1000 and recent-repeat attenuation to 0–1000. The default reduces gain by up to 12%, recovering linearly over 60 seconds |
| Seed / Model | 0 / null | The seed and revision vary the accent reproducibly. You can replace the embedded 141-byte GCG1 motion model |

`Begin` accepts integer priorities from 0 to 1000. Zero or omission forbids that pose. After remaining time, optional arguments are an observation, role, extra words and a score map. Omit the map to score GCH1 habits with confirmed history. An explicit empty map skips the gesture. Equal host scores favor priority, then the less recently seen pose. Unresolved ties skip. Train custom preferences with `habits/teach.py`.

The start budget uses simulation time. Review mode also checks elapsed real time. With 1000 ms left and a 650 ms reserve, a gesture starting at 340 ms can first appear at 360 ms. A start at 350 ms is already late. The first visible receipt must arrive before the line ends and before 2000 ms of simulation time have passed since the start. Interrupting an unseen pose leaves no receipt.

### Saving and loading

Use a monotonic simulation clock in milliseconds. After callbacks, call `Capture(nowMs, checkpoint)` at the latest sample time during a line. Keep the old save on an empty result. Persist the text and an independent checkpoint number atomically. Call `Restore(snapshot, nowMs, checkpoint)` to load. A rejected snapshot or clock reversal blocks the instance until a valid restore or explicit `Clear(nowMs)`.

GCHS1 is compatible with `GestureRetention` using the same identity and ordered gesture and moment lists. Retain up to 16 recent observations and 16 recent decisions for one week. Eight weekly buckets have weights from 8 down to 1. Up to 64 confirmed receipts expire after eight simulation weeks. Offline time does not age the save. Loading never resumes an old pose or resubmits a request. The checksum detects damage. Authentication and rollback protection belong to the host.

## Evidence and replay

[Protocol](tests/PROTOCOL.md) · [16 original cases](tests/cues.tsv) · [All results](evidence/cpu-paired.txt) · [First five-line run](evidence/chime-first.txt)

| Mode | Still | False lifts | Missed lifts | Begin median / max | Reply median / max |
|---|---:|---:|---:|---:|---:|
| Local habits | 3/16 | 6/8 | 1/8 | 95.5 / 141 µs | No requests |
| CPU review | 13/16 | 0/8 | 5/8 | 347.5 / 486 µs | 216 / 253 ms |

Both paths skipped the same three lines at the proposal stage. Qwen2.5-0.5B-Instruct Q4_K_M approved 3 of 13 proposals and explicitly declined 10. In the separate five-line scene, line 2 had no proposal and the other four got zero. Those four reviews took 276–364 ms in the first run and 345–518 ms in the instrumented run. Labels express an author's preference. This headless check on one Windows computer does not establish general accuracy, verify camera occlusion or exercise a Unity standalone player.

```powershell
python -X utf8 -I -B -S performance/check.py --scratch $env:TEMP --engine $godot --editor $unityExe --dotnet (Get-Command dotnet).Source
```

Choose any combination of hosts. Set `$unityExe` to Unity 2022.3's Unity.exe. By default the tests exercise controlled worker replies, real habit and motion models, interoperable saves and the samples. Add `--story $story` with `--engine` to check the original Windows x64 manifest, worker and asset hashes and replay the five lines and 16 fixed cases. Headless checks simulate renderer receipts. The paired study only samples weights. Both scripts accept `--developer` for a source tree or a package containing DevKit, habits, direction and tendency.
