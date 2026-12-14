# Flag a crate for inspection

[简体中文](README.zh-CN.md)

A simulated warehouse operator wants a colleague to check a crate later. The only effect is a note in memory. It expires when the process exits. The example never changes stock or certifies that a crate has been inspected.

## Run from the repository root

Use the .NET 10 SDK. The project references the local GameCue AI 0.7 library. The repository's `NuGet.Config` clears package sources. No model, network service or device is needed.

```sh
dotnet run -c Release --project examples/inspection --artifacts-path .artifacts/inspection07
dotnet run -c Release --project examples/inspection --artifacts-path .artifacts/inspection07 -- --interactive
```

The first command replays scripted decisions. The second shows one preview and waits for you. Only `y`, `yes` or `是` accepts. For Chinese, pass `--zh` after the `--` separator.

## Read the replay

Brackets show the request tick. In `bay_a@2`, the slot is unchanged and the crate is a new instance.

| Event | Expected outcome |
| --- | --- |
| Two crates share a name | Ask which one. “Nearest” uses distance from the simulated inspector. |
| A replacement arrives before acceptance | Reject the old preview. |
| The chosen crate leaves view after acceptance | Write nothing, even with another crate in view. |
| The operator withdraws | Reject late settlement. |
| The same request arrives twice, then the world reloads | The new preview needs fresh consent. Reload cancels even an accepted request. |
| A fresh request gets duplicate confirmations and settlements | Exactly one note for `bay_b@1` in epoch 2. |

The replay ends with `notes=1`. A failed check returns a nonzero exit code.

## Host responsibilities

In [Program.cs](Program.cs), replace the two sample observations with a stable, visible, authorized list. Keep plausible alternatives. Advance the revision on relevant changes. Capture the actual preview from `Ask`. Check permissions in both `Confirm` and `Settle`. Only the latter may call `AppendNote`. A repeated input creates another request. The host owns message deduplication across runs.

This is an offline teaching exercise with invented observations. It provides no perception, navigation, equipment control or safety interlock. See [LiveCommands](../../docs/COMMANDS.md) and [InteractionSession](../../docs/INTERACTIONS.md).
