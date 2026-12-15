# Change one model and check the part it controls

[简体中文](SWAP.zh-CN.md) · [Developer kit](README.md) · [Local story endpoint](local_story/README.md) · [Author a motion profile](gesture/README.md) · [Compare story models on the same gestures](BEATS.md) · [Prepare a model](../ADAPT.md)

Changing one model rarely requires a full retest. Compare the affected behavior on the same scenes before and after the change. For example, a story model chooses whether a gesture fits this line. The motion network still shapes its intensity and timing. The command reader still interprets the player's verb and target. If the interface, permissions or save format also changed, include the components that depend on them.

| Change | Keep | Recheck |
| --- | --- | --- |
| Story model or its quantization | Reader, motion profile, stable gesture IDs and compatible authorized memories | Reply format, stillness, interruption and late replies. Compare false triggers, omissions and first response on your own scenes |
| Motion weights | Story choices, dialogue and language models | Verify the 141-byte GCG1 profile, curve bounds, interruption and release. Inspect clipping on the rig |
| New room, prop or alias | The existing weights and labels | Register visible names, class names, verbs and permissions. Test positive, negative, tied and disappearing targets |
| Custom command classifier | Scene descriptions and independent evaluation data | Recalibrate cutoffs and test mistaken actions, cancellation and corrections. The built-in reader has no generic GGUF socket |
| Optional retrieval encoder, pooling, prefix or normalization | Source text, labels and unrelated models | Re-encode affected indices. Refit and calibrate heads trained on old vectors. Matching dimensions alone cannot establish compatibility |
| External review model or provider | In-game reader, motion model and permission rules | Run [review qualification](https://github.com/ehu66666y/gamecue-ai/blob/main/docs/REVIEW-QUALIFY.md) separately. Check what leaves the device, refusals, timeouts and fallback |
| Runtime or device | Numerically compatible weights and indices | Compare the same inputs, tail latency, memory, startup, failure handling and offline behavior |
| Files distributed in the game | Results for unchanged components | Regenerate the changed package manifest and checksums, check redistribution rights and notices, test a clean copy |

## Pick one check

Use a trusted, unmodified DevKit with Python 3.11+ and the .NET 10 SDK. Each command needs a new output path. No weights are fetched or retrained. Substitute an existing profile path outside the kit. These commands run on .NET only, so `engineRun` is false. The total `wallSeconds` includes setup and compilation.

```powershell
python -I -B -S check_swap.py story --out protocol.json
python -I -B -S check_swap.py motion --weights ../quiet.bytes --out motion.json
python -I -B -S check_swap.py reader --out reader.json
```

- **Story** runs 74 checks against an isolated loopback fixture, including malformed output, timeouts, cancellations and disconnection. It leaves your service alone.
- **Motion** uses the embedded network when `--weights` is omitted. It checks 32 input combinations, 5,632 curve samples, replay, interruption and corrupt data. `sameAsEmbedded` compares the profile bytes. `changedSamples` counts differences from the embedded curve at matching inputs, actor seeds and times. If the file differs but the count is zero, try other inputs before drawing conclusions. Compare `curveSha256` across reports. The number of changes says nothing about animation quality.
- **Reader** replays 420 three-turn development episodes on the shipped SDK. To test new scenes, use `field.py` and `trials.py` in the developer bundle. Both also require the original SDK. A custom classifier needs a new manifest and evaluation on the build that actually loads it. These three commands do not cover vector indices or external reviewers.

## Ask your actual model

The next command sends up to three fixed synthetic beats to a trusted, running local service, stopping at the first error. Substitute its port and exact model ID. This path accepts an unauthenticated IPv4 loopback [LocalStory endpoint](local_story/README.md). It sends no player text, character history or save file. The report records the model ID. Keep secrets out of it and make sure the service itself processes requests locally.

```powershell
python -I -B -S check_swap.py story --port 8080 --model studio/local-8b:q4 --timeout-ms 3500 --out my-model.json
```

Inspect `choice` and `elapsedMs` for each success. On failure check `failedBeat` and `error`. For `invalid`, check service availability, the exact model ID in the reply and the response format. A model that always chooses stillness can pass. In that case `allStill` is true. Both `qualityScored` and `modelWeightsVerified` are false. An endpoint can reuse an old model ID, so check the loaded version or file digest on the server.

## Finish in Godot or Unity

1. **Connect the replacement.** For story advice, cancel the old request and dispose of the previous worker. Use a fresh worker with `LocalStory.Start(worker, port, model)` in Unity or preload the Godot adapter as `LocalStory` and call `LocalStory.start(worker, port, model)`. Startup only registers a callback. Submit a valid request to confirm connectivity. For motion, [load the profile](gesture/README.md) from the Unity TextAsset's `.bytes` or include it in Godot's export filters and read the byte array. Check `IsReady` or `is_ready()`.
2. **Compare the same performance.** Keep the machine and time budget fixed. Try one quiet line and one that calls for movement. Look for unwanted gestures, omissions, clipping and a clean return to rest. Measure cold startup, P95 and deadline misses on a representative set. Three requests cannot establish those metrics.
3. **Interrupt a request and try an offline launch.** Switch scenes or replace the worker while a reply is pending. Late advice must leave the pose and performance history unchanged. Dialogue should continue without the service. Try a clean export too. A service on your development machine does not ship automatically. Bundle permitted weights and their runtime for a self-contained game. The supplied Windows worker checks a fixed distribution. Replacing its GGUF alone will fail verification. Players do not need to train anything.

See [gamecue-train](https://github.com/ehu66666y/gamecue-ai/blob/main/skills/gamecue-train/SKILL.md) for the optional vector training workflow.
