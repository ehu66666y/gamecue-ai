# Use an existing model on this PC

[简体中文](README.zh-CN.md) · [Story tickets](../story/README.md) · [Bundled worker](../stage/README.md)

If you already run a trusted OpenAI-compatible inference server on this machine, you can give it one small task. It may choose **one authored cosmetic gesture or stillness**. Your game owns the character, animation, permission, interruption and save.

The Windows demo uses the [stage](../stage/README.md) worker with Qwen2.5-0.5B-Instruct. This optional adapter does not change that demo. Its tests use synthetic protocol replies. No larger model was loaded or evaluated.

## Connect a worker

Keep the two LocalStory files for your engine beside StoryWorker and StoryAdvisor in the DevKit. Projects using the optional [weekly summary](../recollection/README.md) can keep it. There is no extra package, service installer or API key.

Already using StoryWorker? On a **fresh** worker, replace its launch call with `LocalStory.Start(worker, port, model)` in C# or `Local.start(worker, port, model)` in Godot, with `Local` preloaded as below. Use trusted local configuration for both arguments. The port must be an integer from 1 to 65535. Supply the exact model identifier echoed by your server. It starts with a letter or digit, has 1–96 ASCII characters and allows `_ . / : + -`. URL syntax, double slashes and double dots are rejected.

A successful launch registers the background provider. It does not probe a port. Wait for `Ready` before a request. Only an accepted submission with the exact advisor instructions and a valid public ticket prompt can connect. Keep using your existing submit, poll and report calls. With GestureRecollection submit `story.Prompt(ticket, now)` or `story.prompt(ticket, now)` while the original ticket is pending.

## A speaking line from start to finish

Copy the class for your engine. This example follows a single speaker at the dock. Replace the authored identifiers and pass a different beat for each line. Call all methods from the game thread with monotonic milliseconds.

1. After explicit opt-in, call `Enable(port, model)` once. Call `Ask(now, beat)` while speaking. A false result means no work started. Let dialogue continue.
2. On subsequent frames call `Poll(now, beat, canShow)`. Pass fresh permission, including whether the actor is still speaking. Only map a returned `nod` or `wave` to a known local animation. An empty result leaves the character alone.
3. After a nonempty result call `Receipt(now, visible)` once within 2 seconds. Pass true only after a visible contribution. A failed start gets false.
4. On pause, change of scene, speaker or save, interruption or line end, stop your animation and call `Cancel()`. Recreate the actor for a different world, save or speaker. Dispose the C# instance or call `close()` in Godot on exit.

### C# 8 · .NET Standard 2.1 / Unity

```csharp
using LSM.GameAI;

public sealed class LocalCue : System.IDisposable
{
    readonly StoryWorker worker = new StoryWorker();
    readonly StoryAdvisor actor = new StoryAdvisor("pier", "slot1", "keeper",
        new[] { "nod", "wave" });
    StoryAdvisor.Ticket ticket;
    int job;

    public bool Enable(int port, string model) => LocalStory.Start(worker, port, model);

    public bool Ask(long now, string beat)
    {
        if (!worker.Ready || ticket != null || !actor.Update(now, "dock", "lost", beat, "warm"))
            return false;
        ticket = actor.Request(now, 6000);
        if (ticket == null) return false;
        job = worker.Submit(StoryAdvisor.Instructions, ticket.Prompt, ticket.Choices.Length, 5500);
        if (job == 0) Cancel();
        return job > 0;
    }

    public string Poll(long now, string beat, bool canShow)
    {
        if (job == 0) return "";
        if (!canShow || !actor.Update(now, "dock", "lost", beat, "warm") || !actor.Pending(ticket, now))
        { Cancel(); return ""; }
        var reply = worker.Poll();
        if (reply == null) return "";
        if (reply.Job != job || reply.Error.Length != 0) { Cancel(); return ""; }
        job = 0;
        var marker = actor.Resolve(ticket, now, reply.Wire, canShow);
        if (marker.Length == 0) ticket = null;
        return marker;
    }

    public void Receipt(long now, bool visible)
    {
        if (job != 0 || ticket == null) return;
        actor.Report(ticket, now, visible);
        ticket = null;
    }

    public void Cancel() { worker.Cancel(); actor.Interrupt(); ticket = null; job = 0; }
    public void Dispose() { Cancel(); worker.Close(); }
}
```

### Godot 4.8

```gdscript
extends RefCounted
const Local := preload("res://addons/gamecue_reader/local_story.gd")
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var worker := Worker.new()
var actor := Advisor.new("pier", "slot1", "keeper", ["nod", "wave"])
var ticket: Advisor.Ticket
var job := 0

func enable(port: int, model: String) -> bool:
    return Local.start(worker, port, model)

func ask(now: int, beat: String) -> bool:
    if not worker.ready or ticket != null or not actor.update(now, "dock", "lost", beat, "warm"):
        return false
    ticket = actor.request(now, 6000)
    if ticket == null:
        return false
    job = worker.submit(Advisor.INSTRUCTIONS, ticket.prompt, ticket.choices.size(), 5500)
    if job == 0:
        cancel()
    return job > 0

func poll(now: int, beat: String, can_show: bool) -> String:
    if job == 0:
        return ""
    if not can_show or not actor.update(now, "dock", "lost", beat, "warm") or not actor.pending(ticket, now):
        cancel()
        return ""
    var reply := worker.poll()
    if reply == null:
        return ""
    if reply.job != job or not reply.error.is_empty():
        cancel()
        return ""
    job = 0
    var marker := actor.resolve(ticket, now, reply.wire, can_show)
    if marker.is_empty():
        ticket = null
    return marker

func receipt(now: int, visible: bool) -> void:
    if job != 0 or ticket == null:
        return
    actor.report(ticket, now, visible)
    ticket = null

func cancel() -> void:
    worker.cancel()
    actor.interrupt()
    ticket = null
    job = 0

func close() -> void:
    cancel()
    worker.close()
```

## Server requirements and privacy

* One plain HTTP/1.1 POST to `127.0.0.1:<port>/v1/chat/completions` per job. The client uses numeric IPv4 directly and never reads credentials, discovers services, listens for requests, follows redirects, negotiates authentication, uses proxies or sends tools. It cannot verify the identity of a local process. Use a server you control and configure it to keep prompts local. Its logging, upstream requests and processing after disconnect are outside this client.
* Only the model identifier, fixed generation settings and two messages leave the worker. The system message is `StoryAdvisor.Instructions`. The user message carries the bounded v1 JSON from the advisor, including public markers, choices, traits, recent events, habit counts and optional weekly weights. Keep identifiers impersonal. Do not put dialogue, player names, credentials or save IDs in marker strings. Shape checks cannot tell what a marker means.
* Generation uses `stream=false`, `n=1`, `temperature=0` and `max_tokens=24`. Require HTTP 200, `Content-Type: application/json` with optional UTF-8 charset, a single correct `Content-Length` and connection close. The client accepts ASCII HTTP/1.0 or 1.1 with up to 4096 header bytes and 16384 body bytes. Streaming, chunked or compressed responses, duplicate headers, escaped JSON keys, Unicode escapes and ambiguous replies fail closed.
* Return the exact requested model, one assistant message with index 0 and finish reason `stop`. Its content string may contain JSON whitespace around a single integer choice from 0 to the number of eligible gestures, with at most 64 characters. For example, if the selected model ID is `studio/local-8b:q4`, the smallest accepted shape is

```json
{"model":"studio/local-8b:q4","choices":[{"index":0,"finish_reason":"stop","message":{"role":"assistant","content":"{\"choice\":1}"}}]}
```

Common optional response metadata include `id`, `object` (`chat.completion`), `created`, `service_tier`, `system_fingerprint`, numeric `usage` and `timings` objects. The parser rejects unknown fields outside these metadata objects, tools, reasoning text, additional answers, duplicate keys, refusals and non-null log probabilities. A server using another response dialect will leave the actor still.

The request budget includes connecting, reading and parsing. The worker deadline and a 15-second provider cap both apply. I/O runs on the worker thread. Cancellation discards the job and closes its socket. Wait for the worker to become ready again. No automatic retries or fallbacks run. A real, accepted zero may record intentional stillness. Errors, bad replies, cancellation and timeouts produce no valid choice, so they cannot create that memory.

## Replay the protocol check

From the DevKit root, set the executable paths and an existing scratch directory. Use Python 3.11+ and one or more of `--engine` (Godot 4.8 console), `--editor` (Unity 2022.3 Unity.exe for its bundled Roslyn and Mono only) and `--dotnet` (.NET 10 SDK). The optional report path must be new.

```powershell
python -B .\local_story\check.py --kit . --engine $godot --editor $unityExe --dotnet $dotnet --scratch $scratch --out .\local-story-run.json
```

The verifier opens two temporary, OS-assigned ports bound exclusively to IPv4 loopback. One serves the fixtures in `check.py` and the other catches unwanted proxy or redirect requests. It never targets an existing service. [Recorded results](evidence.json) include request hashes, client disconnects and checks for expired tickets, vetoes, malformed replies and memory changes. This exercises the protocol on three runtimes. It does not measure model quality, test a Unity player or run IL2CPP.
