# Parcel manifest stress test

[中文](#货单复核压力测试) · [Consumer](Manifest.cs) · [Contention cases](Races.cs) · [Independent check](check.py)

A depot has 65,536 versioned manifest entries. Each of 256 simulated desks sees only 2–8 entries at a time. Several desks can request the same audit. The only possible effect is an in-memory mark on one version of one manifest entry. This test uses synthetic lists and the local parser. It has no model, network, physical sensor or equipment interface.

## Run from the repository root

Use Python 3.9+ and the .NET 10 SDK. The runner restores with the repository's offline NuGet configuration, builds a fresh consumer of [Cooperation.csproj](../Cooperation.csproj) and checks both orderings against an independent Python calculation. Temporary builds stay under `.artifacts/coop09-crowd`.

```sh
python -B experiments/coop09/crowd/check.py
```

On Windows, the following command also uses an installed Unity 2022.3 compiler and managed Mono runtime. It compiles the same C# 8 consumer against the SDK source and .NET Standard 2.1 references. It does not start the Unity editor or test Play Mode or IL2CPP.

```powershell
python -B experiments/coop09/crowd/check.py --editor "C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe"
```

Require exit 0 and `CROWD_OK`. The expected SHA-256 is `0b937e896780dc1b638083e7b1007bcdee142d9464df98e4546dbe9305fa0062`. Each runtime runs once in the original order and once with reversed queue admissions, presented items, bids and settlements. The table gives totals **per ordering per runtime**.

| Check | Expected result |
| --- | --- |
| Version changes while requests are pending | 65,536 distinct changed entries returned by the real perception API |
| Burst scheduler | 17,984 callbacks, 64 cancellations and 128 expired requests |
| Private observations | 128 hint recipients, zero targets granted by hints, 48 seat replacements |
| Bids | 1,280 admitted and 1,280 delayed packets rejected after admission |
| Arbitration | Two 256-way races and 128 eight-way races, 130 winners |
| Marks | 34 writes, 17 verified and 17 with a deliberately lost acknowledgement |
| Reuse | 34 attempts to reopen a spent generation denied, zero stale or duplicate writes |

## What a failure means

1. **The data must reach the observer.** In each of 64 waves the host queues all desks, then changes the four entries each desk is about to read. Every resulting ID, generation, label and distance is checked. Once during the sweep, each desk receives its old cobalt sighting with a current packet timestamp. The old item must disappear while its three current neighbors remain.
2. **A job carries no parcel.** Each desk requests one complete view with a four-tick horizon. Duplicate requests coalesce. The normal limit of 32 can rise to 64. During overload the harness cancels 32 desks, replaces 32 occupants under the same names and deliberately skips steps. The 128 expired requests must never reach the callback. The callback total counts scheduled looks only. Confirmation and final checks obtain additional fresh views.
3. **Information stays local.** A sight can prompt one anonymous directional hint. The recipient still sees only unrelated rows. The host retires the clue session on a roster change. A new occupant cannot import an old peer’s hint or confirmation.
4. **Priority cannot rescue an obsolete request.** In every eight-desk race the four highest-priority contenders lose eligibility. One loses sight before bidding, one has a visible neighbor replaced, one is stopped and one loses sight between submission and arbitration. The remaining four compete by priority and rotation. The harness checks permission withdrawal after a fresh look, closure of a sightline, object and occupant replacement, interruption and expiry.
5. **A missing acknowledgement can follow a real mark.** After every write, before any host closure, a stale listing tries to republish the same generation and issue a fresh approved bid. Both must fail. The second 256-way race reuses the first entry with a newer authoritative generation.

The digest begins with the 65,536 observed generation bytes in manifest order. Each race contributes ten little-endian signed 32-bit integers in round and lane order. They record round, lane, slot, opening generation, eligible count, actual winner, scenario number, mark count, acknowledgement and closing generation. Python predicts these rows using a separate roster and rotation calculation. The runner also checks the totals independently. The digest omits runtime-local receipt tokens and wall time. It is a correctness comparison, with no frame-time or hardware claims.

## 货单复核压力测试

在仓库根目录执行上面的第一条命令即可验证 .NET。Windows 上可用第二条命令额外验证 Unity 自带编译器和 Mono。应正常退出并输出 `CROWD_OK`。程序只在内存里给模拟货单做复核标记，不连接仓库设备。测试没有启动 Unity 编辑器，也没有测量渲染帧率。

- **每次运行都检查真实候选项。** 256 个观察位每次只看见 2–8 条记录。请求排队后，宿主更换即将读取的货物版本。64 轮扫描必须逐条看到全部 65,536 条更新。另给每个观察位送入一次时间戳最新、货物版本已旧的目击，旧货物不能成为目标。
- **区分传话与目击。** 128 名接收者只有方位提示和无关候选。排队期间分别撤销、换人和跳过截止时间，最终调度 17,984 次，取消 64 次，过期 128 次。确认与结算另行获取新视野。
- **让过期申请拥有更高优先级。** 先做两轮 256 人争用同一货单，再做 128 轮八人争用。遮挡、可见邻项被替换和人工撤销都应淘汰相关申请。核对同名换人、权限收回、租约过期和相同优先级下的轮换。
- **区分写入与回执。** 每种顺序均写入 34 次，其中 17 次故意丢失成功回执。全部 34 次旧版本重新开放均被拒绝。正序和逆序分别与 Python 独立推算的总数及摘要核对，过期写入和重复写入都应为零。
