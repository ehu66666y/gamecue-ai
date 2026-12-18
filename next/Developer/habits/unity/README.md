# Ferry gestures for Unity 2022.3

[简体中文](README.zh-CN.md)

Give a speaking character a small nod or a raised index finger. The [studio profile](../studio/studio.gch) offers one pose or skips the line. A background provider can veto it. The embedded GesturePlayer shapes the pose weight from the delivery. The game owns the skeleton, permission, speech timing and evidence that the movement was visible.

## Put it on a character

1. Import the kit’s `CSharp/Runtime` once. Place [GestureDirection](../../direction/runtime/GestureDirection.cs), [GestureHabits](../runtime/GestureHabits.cs) and [GestureRetention](../retention/runtime/GestureRetention.cs) beside those files inside the **same assembly** as LocalStoryWire. Skip any file already present.
2. Copy [sample](sample) to `Assets/Ferry`, **outside** the engine-free runtime assembly. Preserve its `Editor` folder. Leave the check driver and tests outside Assets. Copy the profile into Assets as `studio.txt` and assign the TextAsset.
3. Add **GameCue → Ferry gestures** to the GameObject with the SkinnedMeshRenderer. Assign the Game camera, world, save slot and speaker before play. Use one visible skin with both bones. Humanoid resolves Head and RightIndexProximal from a parent Animator. For Generic rigs, or a custom hand, assign both exposed Transform references. Keep optimized-away bones exposed when importing the rig.
4. Adjust the signed angles and **local** axes for your bind pose. Start with a slightly bent finger. The defaults pitch the head +7° about local X and extend the finger −19° about local Z at full weight. Flip a sign or change the axis for a mirrored rig. The component drops its previous offset in Update and composes a fresh one in LateUpdate. Keep these two joints free of later competing writers. If another system takes over a joint, release preserves its new rotation.

This sample assumes a single skin and a normal Update-mode Animator. A split head/hand mesh, a constrained rig or a custom animation graph needs its own binding and visibility checks. Never point the fields at gameplay transforms. Stop before changing the rig or active camera.

## Rehearse without a model

Use a separate rehearsal character in Play Mode. Select the component and click **Start offline rehearsal**. The inspector owns a synthetic provider on a local thread. It opens no socket, starts no executable and writes no save file. Ending rehearsal or closing the inspector releases it.

* Enable **Prepare before speech**, click **Thank the ferryman**, then **Start speaking** within 3.5 seconds. A prepared answer waits for speech. **Revise line** cuts a pending answer or active pose immediately.
* **Explain the mooring rule** offers an index lift. **Listen for the bell** should skip locally. **Veto proposal** returns an explicit zero. Neither a zero nor a timeout earns a visible receipt here.
* Click **I see this motion in the Game view** only while the joint visibly moves. The button requires a same-frame draw callback from the assigned camera. Scene view and a positive weight alone cannot confirm. Pipelines without OnWillRenderObject can use the game callback below.
* **Capture in memory** and **Restore checkpoint** demonstrate reload while this inspector remains open. Wait 1.8 simulation seconds after each decision. By default the advisor also guards repeats for 18 seconds. To try the profile’s own repeat cap, enable **Allow Repeat** before entering play. Confirm two nods and try thanking again. The third identical offer stays quiet.

## Connect dialogue

On the main thread, pass an already approved, ready StoryWorker. Its owner can start a trusted provider with `StartProvider` or a verified local worker with `Start(directory, pinnedSha256)`. Check Ready across frames. Only the director polls or cancels its job. Interrupt each borrowing actor before the owner disposes the worker. There is no implicit provider or fallback gesture in a player build.

```csharp
// actor is GameCueSamples.GameCueFerry. worker belongs to the game.
var preview = new LSM.GameAI.GestureDirection.Frame(actor.Speaker, "ferry_deck",
    "crossing", "thanks_the_cloud_ferryman", "grateful", revision, allowed, false);
var line = actor.Begin(worker, preview, new GameCueSamples.FerryDelivery(
    .52f, .46f, .12f, .78f, .55f)); // emphasis, pace, fatigue, familiarity, energy
// A null line means skip. For an immediate reading set speaking=true at Begin.

// Before LateUpdate, and immediately on changes, supply current dialogue facts.
actor.UpdateLine(line, new LSM.GameAI.GestureDirection.Frame(currentSpeaker, scene,
    plot, beat, tone, currentRevision, stillAllowed, speaking));

// Only in a callback that verifies this motion contributed to the intended view.
// Capture the ticket and frame number for that draw. Keep them through the callback.
actor.ConfirmVisible(lineForDraw, frameForDraw, gameCamera);

// At line end.
actor.EndLine(line);
```

Each Begin replaces the previous line. Change the nonnegative revision on edits, prop changes or loss of pose availability. A changed speaker, scene, plot, beat, tone, permission, revision or ended speech cancels the line. Set `actor.AllowGestures = false` or call `actor.Interrupt()` on any other loss of control. Treat occluded hands and invisible characters as unconfirmed. Stale, duplicate and overwritten contributions are ignored. A completed unseen gesture adds no receipt. The inspector’s camera signal only enables a human confirmation.

## Save alongside the game

After the frame’s callbacks, call `actor.Capture(checkpoint)`. **Keep the previous save if the result is empty.** Persist the text with its original LF line endings and an independent checkpoint number atomically. On reload call `actor.Restore(text, expectedCheckpoint)` after the actor is enabled. It cancels pending work and rebases receipt ages onto scaled simulation time. A rejected restore blocks new cues until a valid retry. Preserve actor identity, profile, catalog and moment order. The [save contract](../retention/README.md) covers integrity and expiry. The application owns authentication and rollback protection.

## Recheck on Windows

From this directory with Python 3.10+, set `$kit` to the directory containing CSharp/Runtime, `$unityEditor` to Unity.exe and `$scratch` to a temporary work parent.

```powershell
python -X utf8 -I -B -S check.py --kit $kit --editor $unityEditor --scratch $scratch
```

Unity 2022.3.62f2c1 Roslyn compiled the runtime, player component and separate Play Mode inspector with C# 8 and warnings as errors. Bundled Mono passed 50 managed checks covering the real studio profile, synthetic advice, cancellation, delivery curves, quaternion composition, pose ownership, visible callbacks and reload. No editor scene, live rig, camera, model process or player build ran. Verify the bone axes, occlusion and callback timing on your character.
