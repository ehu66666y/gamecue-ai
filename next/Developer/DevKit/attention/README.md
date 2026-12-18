# Where should a character look?

[简体中文](README.zh-CN.md) · [Integration guide](../README.md)

A sees light to the east at tick 10. B hears about it at tick 12. At tick 14 A realizes the observation was wrong. B still has a reason to glance east until the host delivers the correction or the evidence expires. The direction alone never identifies a usable object.

Use `Attention` for interruptible reactions such as looking, listening or asking a question. The host decides who can see, hear and communicate. Keep one instance per actor on a single simulation thread. On reload, recreate the session and the observers. Use the same monotonic tick for all actors.

## Godot 4.8

```gdscript
const Focus := preload("res://addons/gamecue_reader/coop/evidence/attention.gd")
const Journal := Focus.Journal

func example() -> void:
    var space := Journal.Session.new(12)
    var a := Focus.new(4, 1, 1, space)
    var b := Focus.new(4, 2, 1, space)
    var note := a.observe(10, 12, Journal.SIGHT, Journal.EAST, 2)
    # The host has authorized this communication.
    b.tell(a, note, 12)
    var suggestion := b.read(2, 12)
    if b.current(suggestion, 13):
        print(suggestion.response, suggestion.direction)
    var correction := a.retract(note, 14)
    b.notify_retraction(correction, 15)
    assert(not b.current(suggestion, 15))
```

## Unity or C#

```csharp
using LSM.GameAI.Cooperation;

var space = new ClueJournal.Session(12);
var a = new Attention(4, 1, 1, space);
var b = new Attention(4, 2, 1, space);
int note = a.Observe(10, 12, ClueJournal.Sight, ClueJournal.East, 2);
b.Tell(a, note, 12);
var suggestion = b.Read(2, 12);
if (b.Current(suggestion, 13))
    System.Console.WriteLine(suggestion.Response);
var correction = a.Retract(note, 14);
b.NotifyRetraction(correction, 15);
System.Diagnostics.Debug.Assert(!b.Current(suggestion, 15));
```

In C# 8 put the using directive at file scope and the statements in a method. The constructor takes the world ID, actor seat, scene version and session. Assign each actor a unique seat. Map categories 0–15 to your own reactions. Observations expire at the first tick outside their lifetime, tick 22 in this example. The journal keeps the last 16 entries per observer.

| Result | Host behavior |
| --- | --- |
| `look` or `listen` | Call Current immediately before use. Only sample a clip if the cue still holds. |
| `ask` | Equal evidence points in different directions. Current returns false. Ask or leave the current pose unchanged. |
| Empty | No evidence is available. Keep the current animation or use another host policy. |

Prefer the latest **observed time**. For a tie, prefer sight, then sound, then a peer's hint. Repeating a message adds no weight. A sight may travel one hop. An update or retraction in the same category retires the previous suggestion, even after a conflict clears. Other categories remain eligible until their own expiry, retraction or eviction. Pass corrections inside a trusted host. They carry no network authentication. This optional layer stores no persistent reactions.

## Test two characters and one shared item

`tests/ArchiveDesk.cs` and `tests/archive_desk.gd` show a character following a direction to obtain a fresh observation, then asking to index a sketch. The host confirms each participant's request and arbitrates in one ClaimRoom. Vary order, priority, language and world state. Check occlusion, disconnect, cancellation, replacement, reload and lost acknowledgements. Effects are in-memory counters. The tests do not connect to physical equipment.

From the kit root run the following command with your installed hosts. The Unity option uses the bundled compiler and Mono.

```powershell
python -I -B -S attention/check.py --engine $engine --editor $editor --dotnet (Get-Command dotnet).Source --out observer-results.json
```

The test compares host traces line by line. Keep animation separate from control and hand control back immediately on interruption.
