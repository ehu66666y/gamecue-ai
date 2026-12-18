# A story cue while the dialogue keeps playing

[简体中文](README.zh-CN.md)

`StoryWorker` runs one optional adviser away from the game thread. It answers the [actor's current ticket](../story/README.md). Dialogue, permissions, interruption and the actual pose stay with the game. Leave the worker unstarted to run without a model, DLLs or network. The local provider needs Windows x64 and a trusted `GameCueStory` folder alongside the game. Players need neither Python nor a model server.

## Start and use a worker

Call `start` once during a quiet moment. The return value means the background thread launched. Check `ready` before submitting a ticket. Godot 4.8 looks beside the exported executable or in the project root in the editor.

```gdscript
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var worker := Worker.new()

func _ready() -> void:
    worker.start()

func submit_ticket(ticket) -> int:
    return worker.submit(Advisor.INSTRUCTIONS, ticket.prompt, ticket.choices.size(), 3500)

func _exit_tree() -> void:
    worker.close()
```

For Unity pass the absolute folder from your own installation. In a standalone Windows player, `Application.dataPath` normally ends with the game's `_Data` folder. A separate editor test can pass a folder outside the Unity project.

```csharp
using System.IO;
using LSM.GameAI;
using UnityEngine;

public sealed class StoryHost : MonoBehaviour
{
    public readonly StoryWorker Worker = new StoryWorker();

    void Awake()
    {
        string game = Path.GetDirectoryName(Application.dataPath);
        Worker.Start(Path.Combine(game, "GameCueStory"));
    }

    public int SubmitTicket(StoryAdvisor.Ticket ticket) =>
        Worker.Submit(StoryAdvisor.Instructions, ticket.Prompt, ticket.Choices.Length, 3500);

    void OnDestroy() => Worker.Close();
}
```

Keep the worker instance, returned positive job ID, actor and **original ticket** together on the game thread. A zero job ID means no work was accepted. Poll with `worker.poll()` or `Worker.Poll()` on following frames. A null result means no reply. Each reply is delivered once, with `job`, `wire`, `error` and `elapsed_ms` (PascalCase in C#). When the job matches, check `Pending`. Hold early answers until the speaker enters the line. Pass the wire to `Resolve` with current permission. Failed submissions and replies consume their ticket with an empty wire and permission set to false. Confirm visible animation using `Report`.

On a changed beat or interruption call `Cancel`, discard local results, and revoke the ticket in the advisor. `Busy` then clears immediately. Wait for `Ready` before submitting again. One process holds at most one request, including an unread reply. The local CPU abort callback detects a cancellation byte or deadline. The host drains a racing answer through the cancellation acknowledgement before reuse. No acknowledgement within 750 ms closes that channel. `Close` is for teardown and joins the background work. The read-only child gets a short stop window followed by forced termination if necessary. A parent process handle guards against an orphan even if the input pipe stays open.

## What the local model decides

Only the fixed instructions and compact marker JSON go to Qwen. Job IDs, choice count and the monotonic time budget belong to the transport. Never feed it dialogue text, keys, account data or a save snapshot. The wire permits exactly `{"choice":0}` for stillness or one digit 1–8 within the current list. Missing, oversized, late and malformed answers cannot authorize motion. Errors remain distinct from a valid zero.

Here the small Qwen2.5-0.5B-Instruct Q4_K_M had a bias toward zero when asked to fill in a JSON digit directly. The CPU worker first scores the next-token logits of `Yes` and `No` for a single question added after the ticket, “Should this actor emphasize the current line with a gesture? Answer Yes or No.” A strict Yes wins. With multiple eligible gestures a second pass ranks their one-based digit tokens after the JSON prefix. The worker serializes only that choice. There are no tests for particular story tags in the worker. Only the common system prefix is reused. Actor history comes from each ticket.

## Use a different model

Supply your own completion function to `StartProvider` or `start_provider` instead of starting the Windows child. A local inference library or an existing LAN client can implement this callback. Its arguments are `instructions, prompt, count, timeoutMs, shouldStop`. It returns the canonical reply string. Keep endpoints, authentication and engine objects out of the prompt. The default child process speaks over private pipes. For a developer-operated chat endpoint on this computer, see the [optional local HTTP adapter](../local_story/README.md).

```csharp
public static StoryWorker Connect(StoryWorker.Provider complete)
{
    var worker = new StoryWorker();
    if (!worker.StartProvider(complete)) throw new System.InvalidOperationException();
    return worker;
}
```

```gdscript
func connect_model(complete: Callable) -> bool:
    return worker.start_provider(complete)
```

The callback runs on a background thread. Apply the supplied timeout to connection and reads. Check `shouldStop()` or `should_stop.call()` during waits. An in-process provider owns its own cancellation. In particular, Godot joins the thread on exit, so an unbounded callback can block teardown. No LAN request was made in these tests.

## Verify the original Windows worker

This check needs the original `GameCueStory` directory from the matching full Windows x64 Studio player. Keep the folder intact, including `Licenses`. The portable source build includes the [checker](check.py) and [worker source](worker.cpp) but omits the executable, model, CPU libraries and packaging tools.

From the built or extracted `DevKit` directory, use Python 3.11+ and the .NET 10 SDK. Set `$story` to the trusted folder and `$godot` to the Godot 4.8 console executable. Choose a new report path.

```powershell
python -X utf8 -I -B -S stage/check.py --folder $story --engine $godot --output ../story-check.json
```

Add `--editor $unityExe` with the path to Unity 2022.3’s `Unity.exe` to include its compiler and Mono. The checker verifies the original distribution manifest, executable, model and CPU libraries. An optional `--expected-sha256` checks the executable against an additional trusted digest. Pass that executable digest as the second `Start` argument in a release.

For an [adapted story model](../../autostory/README.md), use the candidate’s verified manifest and stage a fresh copy of the samples. This checker accepts only the original distribution.

### Recorded local run

[Machine-readable evidence](results.json) covers 17 synthetic inputs per host, including eight new scenes after prompt development, two matched history changes and one two-choice request. Column 8 of [cases.tsv](tests/cases.tsv) gives the authored baseline preference. Only the eight `held_` rows are scored against it. All three runtimes agreed on all prompt hashes and choices. Seven of eight new scenes matched that preference. The urgent flood warning stayed still. Both previous gestures, recorded 25 seconds before the current beat, changed a 1 into a 0. These few authored cases test responsiveness to context. They do not estimate general accuracy or aesthetic quality.

| Host | Ready in ms | First reply in ms | Later median in ms | Peak submit / poll in µs | Cancel to ready in ms | Close during work in ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Godot 4.8 | 446 | 268 | 124 | 47 / 12 | 9.9 | 10.8 |
| .NET 10, C# 8 | 478 | 271 | 124.5 | 22 / 48 | 30.7 | 15.9 |
| Unity 2022.3 Mono, .NET Standard 2.1 | 467 | 269 | 122.5 | 24 / 63 | 31.0 | 47.0 |

Four inference threads ran on one Windows machine with local files. These are individual observations. The check also covers empty and malformed replies, duplicate keys, queue rejection, timeout, cancellation, recovery, corrupt model and library, shutdown during load and inference, and parent loss. The orphan guard exited in 12.8 ms with an open input pipe. No Unity player or IL2CPP build was exercised.

Mono can prepend a byte order mark to the first frame after a switch to a UTF-8 console. The sender pins the pipe to ASCII. The test checks the encoding and requires an actual first reply.
