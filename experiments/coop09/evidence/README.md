# Remembering where to look

[简体中文](#角色线索记录) · [Current perception](../../../docs/PERCEPTION.md) · [Simulation boundaries](../../../docs/EMBODIED.md)

Mei sees light to the east at tick 10. At tick 12 she tells Jun. At tick 13 Jun remembers a three-tick-old hint. At tick 14 both records expire. Jun still needs a fresh observation through the game's own visibility and permission checks to identify or use anything.

This experiment records a small set of game facts on the game thread. It has no model, network, file I/O, scene query, command or hardware interface. Use [ClueJournal.cs](ClueJournal.cs) with C# 8 and .NET Standard 2.1, or preload [clue_journal.gd](clue_journal.gd) in Godot 4.8. The two implementations use the same numbers and checkpoint bytes.

## One explicit exchange

In this room only, category 2 means light. The host has already checked the sighting, the public category and permission for this pair to communicate.

```csharp
using J = LSM.GameAI.Cooperation.ClueJournal;

static class Example
{
    public static void Main()
    {
        var room = new J.Session(17);
        var mei = new J(42, 1, 7, room);
        var jun = new J(42, 2, 7, room);
        int sight = mei.Observe(10, 4, J.Sight, J.East, 2);
        if (sight == 0 || jun.HearFrom(mei, sight, 12) == 0) return;
        var hint = jun.Read(13)[0];
        System.Console.WriteLine(hint.Age); // 3
    }
}
```

```gdscript
extends RefCounted
const J := preload("res://evidence/clue_journal.gd")

func exchange() -> void:
	var room := J.Session.new(17)
	var mei := J.new(42, 1, 7, room)
	var jun := J.new(42, 2, 7, room)
	var sight := mei.observe(10, 4, J.SIGHT, J.EAST, 2)
	if sight == 0 or jun.hear_from(mei, sight, 12) == 0:
		return
	print(jun.read(13)[0].age) # 3
```

## What the host owns

- Assign one journal to each `(world, actor, revision, session)`. Use positive signed 32-bit integers for world and save slot. Give each actor a stable anonymous number from 1 to 256. A nonnegative revision identifies shared room content and the category vocabulary. Change it when those meanings change. Keep observation sequences, load epochs and command receipts separate.
- Share one **session object** among the live actors. Create a fresh one on each load, even for the same slot. Separate saves use distinct slots. A matching number alone cannot connect two running rooms. Validate `Valid` / `valid` after construction. An invalid scope stays inert.
- Only call `Observe(tick, ttl, origin, direction, category = 0)` for a new observation the host has chosen to retain. Each call is a new event, including multiple calls in one tick. Origin accepts `Sight = 1` or `Sound = 2`. Direction is a shared world sector, north, east, south or west numbered 1–4. Convert actor-relative directions first. Category 0 is generic. Reserve 1–15 for public classes broad enough to cover many objects. Never encode object handles, individual identities, secrets or permissions in these numbers.
- Call `HearFrom(sender, sourceSequence, tick)` only when the game permits that specific exchange. A live sight becomes a `Hint = 3` at the receiver. Sounds and hints stay local. Each listener accepts only increasing sight sequences from each sender, so late or repeated deliveries stay rejected even after eviction and reload. Both write methods return the new local sequence or zero on rejection.
- Supply a shared monotonic simulation clock. Ticks start at zero, lifetimes span 1–3,600 ticks and the exclusive expiry must fit in a signed 32-bit integer. Reading, saving and checking a well-scoped delivery advance the receiver's clock, including duplicate and expired deliveries. Time never rewinds. Sequence numbers start at one and stop at 2,147,483,647.
- `Read(tick)` returns independent copies, oldest first, of live entries among the last 16 accepted events. An expired entry leaves a gap. A rollback returns an empty list. `Age = tick − ObservedTick`, even for delayed hints. Use these facts only to suggest **where to look**. Refresh visibility, reach and access at use time. Keep the journal with trusted game code. Passing a journal to another script gives that script access to its entire history window.

## Reload and replay

Save every actor at one tick with `Save(tick)` / `save(tick)`. An empty byte array means failure. Persist those bytes privately with the corresponding world state. On load, create a new session with the same slot and new journals with matching world, actor and revision. Call `Restore(data, tick)` / `restore(data, tick)` **before any use**. Restore once, at or after the checkpoint tick. Later loads age the facts normally. A rejected restore leaves the new journal untouched. Publish the restored group only if every actor succeeds. Discard old approvals and obtain fresh observations separately.

Schema 1 uses little-endian 32-bit words in the following order. A save occupies `44 + 8 × peerCount + 36 × liveCount` bytes, at most 2,660.

| Part | Contents |
| --- | --- |
| Header | `GCJE` bytes, version 1, slot, world, actor, revision, checkpoint tick, latest local sequence, peer count, live count |
| Peers | Up to 255 pairs in ascending actor order. Each stores the sender number and largest accepted sequence, including expired deliveries. |
| Live events | Up to 16 rows in ascending local sequence. Each stores sequence, source actor, source sequence, origin, direction, category, observed tick, received tick, exclusive expiry. |
| Trailer | Unsigned FNV-1a 32-bit checksum over the preceding bytes. All other numeric words are signed. |

No transcript, object reference, interaction state, credential, session object or in-flight work is serialized. The slot and peer numbers, sequence counts and timing still reveal activity. Keep the snapshots out of model input. The checksum detects accidental changes. The host must authenticate untrusted saves and prevent mixing checkpoints or replaying an obsolete world snapshot.

## Verify both runtimes

Run from the repository root with the .NET 10 SDK, PowerShell and a local Godot 4.8 console executable. The [runner](checks/verify.ps1) uses the repository's offline NuGet configuration and stages a separate headless project under `.artifacts/coop09-evidence/verify`.

```powershell
pwsh -NoProfile -File experiments/coop09/evidence/checks/verify.ps1 -Godot "C:\Godot\Godot_v4.8-stable_win64_console.exe"
```

Require exit 0 and `CLUE_CROSS_OK (204 bytes, trace 3322346320)`. Each engine restores the other's bytes and checks subsequent eviction. The 192-tick replay covers eight actors, 1,229 accepted deliveries and 184 snapshots. The checks also exercise a full peer table, overflows, invalid fields with recalculated checksums, every single-bit flip and every truncated prefix of the 204-byte example. These are simulation checks outside the Unity editor.

## 角色线索记录

每名角色只保留最近 16 次写入中尚未过期的线索。上例里，梅在第 10 步看见东边有光，第 12 步告诉君。第 13 步时这条消息已经过去 3 步，第 14 步原始目击和转述一起失效。线索只能提示观察方向。识别目标和执行交互前，游戏必须重新检查可见性、距离和权限。

- 在游戏线程上用 `J.new(世界号, 角色号, 内容版本, 会话)` 创建记录。世界号和存档槽号是正整数，角色号为 1–256，内容版本从 0 开始，同一房间共用。内容或分类含义变化时更换版本。每次读档都用原槽号新建会话对象，隔离旧场景。
- 游戏先确认感知结果和分享权限，再写入允许保存的事实。方位 1–4 依次表示北、东、南、西。分类默认 0，1–15 只代表公开的大类。禁止把物体编号、凭据或权限塞进数字字段。仅目击可转述一次，声音和转述不能再传。重复或乱序的旧消息即使被挤出记录，读档后仍会被拒绝。
- 使用单调递增或持平的模拟步数。寿命为 1–3,600 步，到期步不再有效。写入返回本地序号，失败返回 0。存档时所有角色使用同一步数，读档时在首次使用前逐一恢复。全部成功后再换入新场景。存档上限为每人 2,660 字节，校验和用于检测意外损坏。存档来源、完整批次和防回滚由游戏负责。
- 上面的命令在隔离项目里双向互读 C# 和 Godot 存档，检查过期、跨角色隔离、重复转述和回放一致性。示例只验证模拟逻辑，不接入真实设备。
