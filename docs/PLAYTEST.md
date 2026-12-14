# Replay your own LiveCommands turns

[简体中文](PLAYTEST.zh-CN.md) · [Connect a live action](COMMANDS.md)

Try a command against your own visible objects before wiring up a game action. Run these commands from the **source checkout** with Python 3.10+, its standard library and at least one of the runtimes below.

```sh
python scripts/check_commands.py examples/command-check.json --dotnet
python scripts/check_commands.py examples/command-check.json --godot godot
python scripts/check_commands.py examples/command-check.json --godot godot --dotnet --min-exact 1 --max-differences 0 --report check.json
```

- `--godot` takes a Godot 4.8 executable on PATH or a quoted path. Use the console executable on Windows, the binary on Linux, or e.g. `"/Applications/Godot.app/Contents/MacOS/Godot"` on macOS.
- `--dotnet` uses a stable .NET 10 **SDK** on PATH, including its installed targeting packs. This measures the C# runtime on .NET 10. Unity Mono, IL2CPP and on-device performance need separate runs in the target game.
- Supply both flags to compare each decision. The script stages the checked-in runtime and replay drivers in fresh temporary projects. It disables package sources for the SDK build. The JSON supplies data only. Each row calls `Ask` on a fresh decision, with no confirmation, settlement, game callbacks or custom driver.

## Write a replay

Copy [the two-world example](../examples/command-check.json) to a private directory. Files are UTF-8 JSON. Use three sections.

1. **worlds** describes a fixed observation per world. Supply a unique `id`, an `actor` ID, optional spoken `addresses` (up to 16), a `verbs` dictionary of 1–128 action IDs with 1–32 literal phrases each, and up to 128 visible `items`. Include the spoken form explicitly. IDs alone do not count as aliases.
2. **turns** contains a unique `id`, the `world` ID and `text` for each row. Set `offeredVerb` to an action ID only when answering a current question such as “Which buoy should I inspect?” Earlier rows provide no conversational state.
3. **expected** maps every turn ID to exactly one answer. Use `none` for dialogue, `cancel` for withdrawal, `clarify` for a request needing another question, or an available `verb/target` pair such as `inspect/red` for a preview. For a separate key, move just the map into its own JSON file, remove `expected` from the input and pass `--labels answers.json`.

Each item requires a unique `id` in that world, a `label`, 1–32 allowed `verbs`, and four numbers. Set `distance` from the actor and `player_distance` from the player in the same units. Both are nonnegative. `horizontal` increases to the right. `alignment` ranges from −1 to 1, with 1 directly in view. This replay schema requires all four measurements. Avoid inventing zeroes for unknown measurements. Optional fields include `names` (up to 16 aliases), `tags` (up to 32 IDs) and `generation` (default 1, maximum 2⁵³−1).

Use 1–64 ASCII letters, digits, periods, underscores or hyphens for IDs. Use plain, nonempty single-line text. Limits in UTF-16 code units are 256 for turns, 128 for item labels and 64 for aliases. Trim aliases. Avoid control characters, angle brackets and triple backticks. The reader reserves U+E000 through U+E002 for internal use.

**Reference policy matters.** By default the reader filters by permission before ranking candidates. At the example pier, “Mark the nearest buoy” can pick gold because only gold permits marking. With `--strict-reference`, the nearer red buoy wins the reference first. Its missing permission leads to `clarify`. Use the mode and answer key that match your game. Both modes require the game to supply the visible items and their permissions.

## Read the results

The console reports each host separately. `--report PATH` creates a new JSON file and refuses to overwrite a file. `errors` and `different_rows` use **one-based positions in turns**. A one-host run leaves `different_rows` null. An empty list means both hosts agreed on every route and preview pair. Two hosts can agree on the same wrong answer.

| Gate | What it measures |
| --- | --- |
| `--min-route` | Correct route on all turns. All preview pairs share one route. |
| `--min-exact` | Correct route and, for previews, the exact action and target on all turns. |
| `--min-pair` | Exact pair among expected previews, including misses in the denominator. |
| `--min-cancel-recall` | Cancellations recognized among all expected cancellations. |
| `--max-false-previews` | Preview count where dialogue, cancellation or clarification was expected. |
| `--max-wrong-targets`, `--max-wrong-verbs` | Each mismatch counted separately when both answers are previews. |
| `--max-p95-us` | Upper bound on the host's p95 in microseconds. |
| `--max-differences` | Number of differing decisions allowed across two hosts. Timing and reason wording are excluded. |

Pass rates as fractions between 0 and 1 and counts as nonnegative integers. A rate without samples shows a dash and JSON `null`. An explicit threshold on that rate fails. Each threshold applies to every selected host. Exit **0** means the replay completed and all requested gates passed. Without gates, errors are informational. Exit **1** means a gate failed. Exit **2** means the input, runner or report path needs attention.

The p50, p95 and p99 values use nearest-rank timing over individual `Ask` calls, including the first. Startup, scene setup and report generation are excluded. For small samples the highest percentiles may equal the maximum.

**Privacy and evidence.** Only the scorer receives the answer map. Temporary driver inputs and outputs contain the actual dialogue and are removed on normal exit. Use private temporary storage. The console and report omit utterances and object names. The bundled example is a small regression check. To estimate performance on unseen players, freeze the runtime and rules, reserve independently labelled sessions from other players and scenes before tuning, and record counts and failures. Once you use those failures to tune, collect a fresh test set.

Run `python tests/check_commands.py` for the fast Python checks. Add the same host flags to exercise actual replays, both reference policies and a deliberate threshold failure.
