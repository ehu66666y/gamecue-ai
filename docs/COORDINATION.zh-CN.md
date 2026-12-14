# 同伴该扫描哪台终端？

GameCue AI 0.8.0 · LSM · [English](COORDINATION.md) · [C# 示例](../examples/coordination/Program.cs) · [Godot 示例](../examples/coordination/main.gd)

**这是供游戏和具身仿真开发者上手学习的简单示例。** 同伴能看见窗边的蓝色终端和门边的琥珀色终端。模拟玩家可以确认预览，也可以说“停”。确认成功只在内存里记一条记录。手写向量和模拟回调让整套流程能离线运行。这六项检查不能用来推断复杂数据上的准确率或真实机身上的表现。

## 离线运行

在源码根目录用 Python 3 和 .NET 10 SDK 运行。第一条命令只跑 C#，第二条加跑 Godot 4.8 并逐项比对六个结果。可把最后一个 `godot` 换成 Godot 控制台程序的路径。只跑 Godot 时，在第二条命令后加 `--godot-only` 即可跳过 .NET。

```sh
python examples/coordination/run.py
python examples/coordination/run.py --godot godot
```

[运行脚本](../examples/coordination/run.py)在 `.artifacts` 下的临时目录构建，并为 Godot 单独创建无窗口工程。任一检查失败都会返回错误。

| 操作 | 预期结果 |
| --- | --- |
| “Scan the amber terminal at the door”（扫描门边的琥珀色终端） | 颜色和位置指向同一台，只显示预览，不调用复核服务。 |
| “stop”（停） | 立即撤销凭据。迟到的点击不能确认。 |
| 没有服务时输入“Scan the amber terminal”，没有分享许可时输入“扫描琥珀色终端” | 两台的位置得分相同。两种情况都不发送请求，改为追问。 |
| 英文短句，接上模拟服务 | 异步回调返回排名第一的选项，只生成新预览。 |
| 模拟玩家确认，随后重复提交 | 写一条记录，拒绝第二次提交。 |
| 确认前终端离开视野 | 拒绝过期选择。 |

## 先接入本地指令

同一世界共用一份交互账本，每个角色各用一份 [Perception](PERCEPTION.zh-CN.md) 和 `ReviewCoordinator`。复核默认关闭，这时也推荐用协调器，它会核对帧身份并启用严格指代。C# 用 `new ReviewCoordinator(world, eyes, verbs)`。Godot 先用 `world.reset(1)` 初始化账本，再检查 `turns.configure(world, eyes, verbs)` 是否成功。

| 步骤 | Godot | C# |
| --- | --- | --- |
| 本地处理原话 | `turns.ask(input, frame)` | `turns.Ask(input, frame)` |
| 玩家确认所见的预览 | `turns.confirm(shown.token, fresh, guard)` | `turns.Confirm(shown, fresh, Guard)` |
| 核验并写入一次 | `turns.settle(shown.token, latest, guard, record)` | `turns.Settle(shown, latest, Guard, Record)` |

每一步都在游戏线程重新采样，传入该角色感知器返回的原始帧。同一模拟步内也要递增序号。复制的字典和 [LiveCommands](COMMANDS.zh-CN.md) 的三字段视图无法通过校验。确认和结算都要重查权限，确认成功才可结算。

为“停止”单独绑定输入。同步调用 `turns.invalidate()` / `turns.Invalidate()`，同时停止游戏自己的导航与动画。人工接管、卸载或撤权时也这样处理。不要等服务响应或下一帧。采样失败时，连“停”都可能返回 `stale / invalid_frame`。禁用确认并显示原始采样原因，如 `invalid_live` 或 `stale`。

## 加入复核

示例用 `true` 开启复核，只处理有 2–8 个合格候选的歧义请求。`begin_review` / `BeginReview` 与 Ask 使用**同一原始帧**。每个候选恰好提交一次，公开名称不能重复，每个最多 120 个 UTF-16 码元。真实 ID 留在游戏内。超过八个就请玩家缩小范围。

1. 只读当前候选表里下标为 `rank - 1` 的物品标签。示例把 `hue.amber` 对应的 `["amber", "琥珀色"]` 作为**一组**[属性同义词](SCENE-REFERENCE.zh-CN.md)。不同属性分组，未登记的标签跳过，别从隐藏清单补齐。物名“终端”写入 `names`，动作说法“扫描”登记在 `scan` 下。
2. 属性和名称向量都按原始选项顺序提交。`AttributeEvidence` 和 `SceneReference` 合计只能投一票。分数不足或意见不同时可以请求复核，证据无效就不给预览。
3. 回到游戏线程，重新采样再调用 `finish` / `Finish`。旧任务返回空值时保留最新界面。生成新预览后仍需玩家亲自确认。

## 换用自己的模型

用快速的本地 `string → float[]` 编码函数替换 `Encode`。示例用 `ReviewVote.Cosines` 比较本次请求文本和每个选项的标签向量，向量按原始选项顺序排列。最低分 9000 代表余弦相似度 0.90，领先幅度 1000 代表领先第二名 0.10。请用自己的样本校准，同一模型不能重复计票。耗时的编码放在工作线程预计算，丢弃过期结果。

本地两票一致时无需服务。要启用复核，为每个已验证的本机代理进程创建一个客户端。每次启动代理都生成新凭证，通过私有通道传给客户端。取得许可后单独传入已脱敏的文本。省略这份文本就不会调用服务。以下代码沿用示例中的函数。

```csharp
using var client = new LoopbackReviewClient(verifiedPort, capability);
var shown = await TerminalReview.ProposeAsync(turns, Observe, input, localEncoder.Encode, client, approvedText, "zh");
```

```gdscript
var client := Client.new()
root.add_child(client)
var ready := client.configure(verified_port, capability)
var shown := await propose(input, Callable(local_encoder, "encode"), client if ready else null, approved_text, "zh")
```

客户端只连接[本机复核代理](REVIEW-CLIENTS.zh-CN.md)。由代理选择[本地 GGUF](LOCAL-REVIEW.zh-CN.md)、[局域网模型或 HTTPS API](REVIEW.zh-CN.md)。服务商密钥留在受信任的服务端，不能放进游戏或存档。示例回调只用来验证接线流程，不能代表模型的判断能力。
