# From an uncertain turn to a confirmed game effect

[Program.cs](Program.cs) runs the same synthetic scene on .NET 10 and Unity Mono. [review_bridge.gd](../../godot/tests/review_bridge.gd) exercises the corresponding Godot coordinator and HTTP client. Each run gets a fresh published [review host](../../docs/REVIEW.md), random capability and temporary IPv4 loopback port. No provider fixture, editor session, model download or external service is involved.

Run from the source root with Python 3 and the .NET 10 SDK. This default invocation checks .NET against a disabled broker. The expected result is a clarification with no confirmation token or effect.

```sh
python -B tests/review_bridge/run.py
```

For all six runs, point to an existing [Win64 CPU SDK and Qwen model](../../docs/LOCAL-REVIEW.md), Unity 2022.3.62f2c1 and Godot 4.8. The Unity path locates Roslyn and Mono. The script never starts Unity.

```powershell
$assets = 'C:\GameCueSDK\Assets'
$editor = 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe'
$godot = 'C:\Godot\Godot_v4.8-stable_win64_console.exe'
python -B tests/review_bridge/run.py --native --editor $editor --godot $godot `
    --native-dir (Join-Path $assets 'Plugins\x86_64') `
    --gguf (Join-Path $assets 'StreamingAssets\gamecue\generate.gguf')
```

Add `--broker <review-host-directory>` to test the three files from a tools archive. Otherwise the script publishes the source using `NuGet.Config` with empty package sources. Each invocation builds under a new `.artifacts/bridge08/run-*/` directory and writes `results.json` only after every requested run passes. It records the broker digest, the verified GGUF digest when used, observed decisions and counts.

The local model handles six real queries in each runtime. Each query starts from the same two eligible objects. Fresh observations alternate their order.

| Turn | Expected result |
| --- | --- |
| Ambiguous Chinese request | Clarify without a ticket. |
| English request for the window item | Pick the second-ranked `c2`. Require explicit confirmation and apply once. |
| Same request with ranks reversed | Pick `c1` for the same private object. Apply once after confirmation. |
| Replace that object before consuming the reply | Reject the answer as stale even though its ID and scene revision still match. |
| Revoke permission after confirmation | Recheck authority at settlement and apply nothing. |
| Stop during inference | Retire the active review. The manual turn stays current and cannot settle. |

Expected totals are six guard calls and two effects. The last case deliberately resubmits the cancelled ID once through the client. A `replay` response proves the broker reserved the original request. This test-only check requires the model to remain busy across the 90 ms stop interval. Game code should never retry a cancelled turn. The console harness waits on its own test thread. In a game, keep rendering and resume on the game thread before resampling and consuming advice.
