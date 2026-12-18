# Lantern Lane in Unity

[简体中文](README.zh-CN.md)

Give a speaking character one optional finger lift. Your dialogue system starts the line immediately. A local background model sees authored story markers, traits and recent habits and chooses **whether** to lift. The 141-byte int8 profile shapes **how** the finger moves using five delivery controls. The only animation write is one blend shape on your character.

## Try it on a character

1. In Unity 2022.3 on Windows x64, copy the kit’s `CSharp/Runtime` and `CSharp/Samples/GameCueLantern.cs` under `Assets`. From source, collect `StoryAdvisor.cs`, `StoryWorker.cs`, `GestureRecollection.cs`, `LocalStory.cs`, `LocalStoryWire.cs`, `GesturePlayer.cs`, `GestureWeights.cs` and `LanternDirector.cs` from the respective runtime folders and add `sample/GameCueLantern.cs`.
2. The default [bundled worker](../stage/README.md) runs Qwen2.5-0.5B-Instruct on the CPU. Place the matching trusted `GameCueStory` folder beside `Assets` in the editor or beside the Windows game executable in a build. Keep its assets and licenses together. The component pins the worker executable’s SHA-256. The bundled mode needs no download, port or Python runtime. A missing or mismatched worker leaves the pose alone. Uncheck **Background Advice** before enabling the component to run without any provider.
3. Attach **GameCue → Lantern Lane Finger** to the same GameObject as a `SkinnedMeshRenderer`. Set **Shape Name** to a dedicated blend shape that lifts the index finger at 100. Keep this channel free of Animator curves. Your own mesh must include this pose. The sample supplies no character asset.
4. Set the world, save slot, speaker and traits before the first enable. In Play Mode use the component menu’s **Print gesture status**, then **Read → Explain the bell**. Watch the hand in Game view. The default accent falls at 910 ms. Use **Stop gesture** to cut. A fresh **Welcome a visitor** reading typically stays still with this model. Allow 18 seconds of game time between repeated lifts.

## Wire dialogue callbacks

This example belongs on the object that receives dialogue events. Assign the finger component in the Inspector. Start the voice and subtitles independently. Give each end callback the handle returned for its own line.

```csharp
using GameCueSamples;
using LSM.GameAI;
using UnityEngine;

public sealed class ShopDialogue : MonoBehaviour
{
    [SerializeField] GameCueLantern finger = null;

    public int OnLineStarted(string speaker, string scene, string plot, string beat, string tone,
        string observation = null)
    {
        return finger.Speak(new LanternDirector.Beat(speaker, scene, plot, beat, tone,
            emphasis: .87f, pace: .40f, fatigue: .14f, familiarity: .68f, energy: .82f,
            durationMs: 4100, accentMs: 910, expiryMs: 2350, observation: observation));
    }

    public void OnLineEnded(int handle) => finger.EndLine(handle);
    public void OnSkip() => finger.Stop();
    public void OnCutscene(bool active) => finger.AllowGestures = !active;
}
```

Pass actual speaker IDs on every transition. A different speaker revokes the previous beat. A zero handle means no request was scheduled. Use the observation only for an event this actor perceived, or omit it. The built-in lines use no observations. Scope IDs allow 1–64 ASCII letters, digits, underscores, periods or hyphens. Story markers and up to eight distinct traits allow 1–32. Use normalized delivery values from 0 to 1 and `0 ≤ accentMs < expiryMs ≤ durationMs`, with expiry at most 15000 ms. The worker receives markers and history. Keep transcripts and personal data out of these fields.

## Timing, visibility and saves

- Call the component from the game thread, starting in `Start` or later. `LateUpdate` polls without waiting and applies the sampled weight relative to the initial channel value. A competing writer, disabled rig, mesh change, pause, focus loss or veto cuts the cue. Restoration occurs only while the same channel still contains this component’s last value. Set `AllowGestures = false` for a menu that pauses dialogue independently of Unity time. Re-enabling requires a fresh line.
- Motion follows scaled game time. The worker times out in real time. An early reply waits for the accent. An unconfirmed lift expires. A witnessed lift may continue to the end of the line.
- Assign **Game View** (`GameView`) to the player's Game camera. Leave it empty only when one active camera has the `MainCamera` tag. A missing or ambiguous default earns no automatic receipt. A disabled or destroyed assigned camera cannot hand its role to a second camera. Set `GameView = null` to return to the default.
- Automatic confirmation uses `OnWillRenderObject` from that camera only. Its viewport must fit on the primary display, its layer mask must include the character, and the bounds of the speaking mesh must intersect its frustum. Texture targets, scene views, reflections and shadow-only renderers cannot confirm. This checks the mesh before drawing. It cannot detect a hidden finger, a later overlay or a discarded frame.
- For exact visibility, composited views, render textures or a custom pipeline, enable **Host Confirmation Only** (`HostConfirmationOnly = true`) before the first line. This disables both automatic paths. Have the game confirm only after it knows what reached the player, in the same frame after `LateUpdate`. Keep the original line handle. The explicit calls below trust the host's visibility check and do not consult `GameView`.
- Call `ConfirmVisible(handle)` for a visible lift exceeding 2.4 blend-shape points above the original value. Call `ConfirmStill(handle)` in `AwaitingStill` for an explicit model zero when the speaking actor is visible and the channel remains unchanged. Each decision can be credited once. A timer or the worker's answer cannot confirm visibility. Interrupted, expired, unseen and malformed decisions add no entry to either history. Authored observations such as a heard bell remain separate.
- `Status` distinguishes `Waiting` for the worker, `Queued` for the accent, `Raised`, `Still`, `Guarded`, `Unseen` and failures. `RigReady`, `WorkerReady`, `QueuePosition`, `ReplyMs`, `Weight` and `Error` expose diagnostics. `ReplyMs` excludes time spent waiting for a turn.

## Eight weeks, one actor per save

**Remember Weekly** is on for the Unity sample. The [recollection](../recollection/README.md) follows the same four beat/tone pairs as the Godot scene. Each witnessed decision adds a count to that actor’s current week. The last eight weeks have weights 8 down to 1. Only matching pairs and currently eligible choices contribute to the compact model prompt. Time is measured in scaled game milliseconds. The host thread computes the weights when this actor reaches the head of the queue. A scene, world, save or speaker ID never selects someone else’s history.

Store the complete, nonempty return value from `finger.ExportMemory()` in the protected record for that actor. Call `finger.ImportMemory(saved)` on the matching instance before the next line. Both operations interrupt current work. A bad checksum, schema or scope blocks advice until a valid load or `finger.ClearMemory()`. Clear also resets short history, weekly counts and pending receipts. Update the game’s saved record separately. This component never writes a file or PlayerPrefs.

The weekly format is the Godot sample’s `L2` envelope, with a SHA-256 over the recent history and weekly counts together. The checksum detects damage. Retain your game’s save authentication. A raw `GCM1` snapshot or older `L1` envelope starts with empty weekly counts. Load preserves relative ages and the current week’s phase. `MemorySummary()` inspects recent history and `WeeklyReceipts` counts retained weekly decisions at the last accepted clock.

To opt out, save first, disable the component, turn off **Remember Weekly**, re-enable and import the snapshot. The sample validates both halves of a matching `L2`, keeps only recent history and writes `GCM1` next time. Changing the world, actor, save slot or retention setting starts a fresh role on re-enable. Keep independent records per role.

For a custom host, `new LanternDirector(world, slot, speaker, traits, seed, LanternLines.Moments, rememberWeekly: true)` uses the same two visibility callbacks with the handle and current game clock. Supply your own fixed list of up to eight distinct `beat/tone` pairs for other scenes. The original five-argument constructor keeps its short-history behavior, including an approved zero at the accent. The new overload requires explicit stillness receipts even with `rememberWeekly: false`.

## Several actors, one local model

By default, every enabled component with a valid rig uses the same model process. Each actor retains its own traits, save history, gesture player and line handles. Only the current ticket supplies story context to inference. **Private Worker** gives one actor a separate queue. In bundled mode this also starts another model process. A different worker path, digest, local port, model ID or provider cannot join an existing shared queue.

The queue holds eight actors including one in flight. `QueuePosition` is one-based while waiting for inference and zero afterwards. Replacing a line cancels the old job and puts the new line at the tail. A full queue reports `queue_full` with no automatic retry. Each actor must still have permission at the head. Both game time and elapsed wall time limit the request, including the queue wait. Late jobs drop. Unrelated actors keep their places.

Disabling a component cuts its own work immediately. When the last actor leaves, teardown runs in the background. The next shared worker starts after shutdown. Re-enabling keeps the actor’s in-memory history. A custom host can own one `StoryQueue(directory, digest)`, pass it to each actor’s `SpeakQueued`, and call `Tick` for every live actor on the host thread. Call `Stop` on departing actors and await `CloseAsync()` on the last release. The original `Speak` overload supports an exclusively owned `StoryWorker`. A custom provider must be stateless between requests.

## Choose an existing larger local model

The [local adapter](../local_story/README.md) is **off until your game calls it**. Start with the finger component disabled and **Background Advice** checked. Call this helper once for each sharing actor, with the same trusted port and exact model ID. The configuration stays on this component instance. Call `UseBundledStory()` while disabled to switch back.

```csharp
using GameCueSamples;

public static class LocalCast
{
    public static bool Select(GameCueLantern finger, int port, string model)
    {
        if (!finger.UseLocalStory(port, model)) return false;
        finger.enabled = true;
        return true;
    }
}
```

Selection succeeds only while detached. Check `Error` and `WorkerReady` after enabling. Registration does not probe the server. A valid job sends one background request to `127.0.0.1:<port>/v1/chat/completions` with fixed instructions and public markers. The adapter has no proxy, credentials, redirects or tool calls. The server must echo the exact model ID, send one non-streaming assistant choice with `Content-Length`, then close the connection. Check the server’s own logging and forwarding settings. A slow or incompatible server leaves the pose alone. Keep the line expiry long enough for your hardware.

A custom cast can share `new StoryQueue(port, model)`. For one exclusive worker call `LocalStory.Start(worker, port, model)`, then use `Speak`. Choose one launch path per worker. There is no automatic fallback to another provider.

## Offline checks

From this folder, with Python 3.10+ and the installed Unity toolchain, pass the Editor directory or `Unity.exe` as `$editor`. Set `$worker` to the matching trusted sidecar directory.

```powershell
python -I -B -S check.py --editor $editor --worker $worker --out unity-audit
```

Use an unused output directory. Omit `--worker` for deterministic provider tests alone. Pass the DevKit root or its `CSharp` folder to `--kit` for an assembled build. Use `--scratch <directory>` for an existing temporary parent. The check compiles against the installed UnityEngine assemblies and runs a console harness on Unity Mono. It uses a virtual game clock and synthetic visibility receipts. It never launches the editor.

The six individual CPU trials use this pinned build. Four start from empty histories. Two repeat the explanation 25 game seconds after importing one of the earlier snapshots, outside the repeat guard. The explanation still lifted after a previous explanation and stayed still after the clue. A separate two-actor run shares one queue, cancels the first line, swaps callback handles and lets the remaining actor speak after the first leaves. These are integration fixtures. They give no general accuracy estimate.

The weekly checks cover rollover while queued, eight-week expiry, mixed saves, bad checksums, missing receipts, interrupted decisions, opt-out and clear. On the pinned CPU worker, restoring an `L2` snapshot and advancing seven game days produced another lift and a second receipt. The local server option was registered without submitting to a server here. Its separate [protocol check](../local_story/README.md) uses loopback stubs. No larger model was evaluated.

The console report lists `view_policy_checks` for simulated camera inputs and both kinds of decision. For a Play Mode comparison, keep the actor outside **Game View**, then point another Game camera at the actor and send its output to an undisplayed RenderTexture. `WeeklyReceipts` must stay unchanged. Bring the actor into **Game View** on a fresh line. A witnessed decision should add one receipt. Repeat with **Host Confirmation Only** enabled and verify that only a same-frame host confirmation adds a receipt.

**Play Mode verification remains separate.** On your rig check a nonzero neutral value, an interrupted lift, a competing write, an off-camera line, a time-scale pause and disable/re-enable. Confirm that the neutral pose or the new writer’s value survives and that the ledger gains a played entry only for a visible lift. No rendered Unity frame or IL2CPP build is tested by the console harness.
