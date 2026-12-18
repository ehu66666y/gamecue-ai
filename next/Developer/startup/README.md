# Load the reader during scene startup

[简体中文](README.zh-CN.md)

Use this optional C# helper when the loading screen needs to keep drawing. One worker constructs and checks the `SpeechHead`, then reads 15 synthetic lines with a private reader and ledger. The game gets only the finished model. Skip the separate prelude call.

## Unity 2022.3

1. Import `DevKit/CSharp/Runtime`, [ReaderPrelude.cs](../prelude/ReaderPrelude.cs), [ReaderStartup.cs](ReaderStartup.cs) and [GameCueStartup.cs](GameCueStartup.cs). Keep `GameCueLab.bytes` in a `Resources` folder or assign it in the Inspector.
2. Attach **GameCue → Reader Startup** to a scene object. It starts on enable and logs readiness or an error. Keep input closed while `Model` is null. Check `Loading` and `Error` for status.
3. Bind your game on the main thread. This controller fragment uses `DevKit/CSharp/Samples/LabelDesk.cs`, `GameCueSamples`, `LSM.GameAI.Cooperation` and `UnityEngine`. Assign the component to `startup`. The existing stock desk demo loads its own model.

```csharp
[SerializeField] GameCueStartup startup = null;
readonly LabelDesk desk = new LabelDesk();
SpeechHead bound;
CommandPort port;

void Update()
{
    var ready = startup.Model;
    if (ready == bound) return;
    port?.Stop();
    port = ready == null ? null : desk.Connect(ready);
    bound = ready;
}

CommandPort.View Preview(string line, long tick) =>
    startup.Model == bound ? port?.Ask(line, tick) : null;

void OnDisable() { port?.Stop(); port = null; bound = null; }
```

Stop live ports before calling `Reload()` or `Cancel()`. Disable and scene unload cancel the loader. Keep previews, confirmation and game effects synchronous on the game thread. WebGL players force **Blocking**. Select it on other threadless hosts only during a blocking load.

## Without Unity

Use just the two reader helpers with the runtime. Call `Begin(ownedBytes)` on one `ReaderStartup` and relinquish the array, even on cancellation. Poll `TryTake(out var model, out var error)` once per frame on that same thread. True consumes either a model or an exception. `Cancel()` and a new `Begin` detach the old job immediately. A running constructor or line can still finish. Use `Begin(ownedBytes, blocking: true)` for synchronous startup.

## Measured cost

Windows, milliseconds, median of three fresh processes per row. **Ready** includes **Begin** and polling. **Total** also includes connecting the desk and its first preview of “Label the spool.” Direct measures the constructor without preheating.

| Host | Path | Begin | Ready | First Ask | Total |
|---|---|---:|---:|---:|---:|
| .NET 10 | Direct | 10.00 | 10.01 | 145.78 | 162.97 |
| .NET 10 | Worker | 1.57 | 203.00 | 0.66 | 204.49 |
| .NET 10 | Blocking | 195.97 | 196.51 | 0.50 | 197.20 |
| Unity Mono | Direct | 15.81 | 15.82 | 85.72 | 197.59 |
| Unity Mono | Worker | 1.39 | 195.66 | 0.47 | 196.73 |
| Unity Mono | Blocking | 208.42 | 208.58 | 0.41 | 209.28 |

Bytes were already in memory. Unity asset lookup and copying still run on the main thread. Console polls slept 1 ms between misses, subject to OS scheduling. The longest worker poll was 0.129 ms on .NET and 0.038 ms on Mono. Total elapsed time can increase.

[Raw ticks and checks](results.json) · [Driver](check.py). From this folder run `python check.py --out local.json` with Python 3.10+, .NET 10 SDK and Unity 2022.3.62f2c1 on Windows. Use `--kit` and `--editor` for other locations. A separate copy adds pauses to test cancellation, reentry and stale success or failure. Timings use the original helper. Desktop and WebGL symbols were compile-checked only. No Play Mode, IL2CPP or frame-rate measurements.
