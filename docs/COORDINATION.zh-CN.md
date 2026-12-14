# 同伴该扫描哪台终端？

[English](COORDINATION.md) · [C# 示例](../examples/coordination/Program.cs) · [Godot 示例](../examples/coordination/main.gd)

**这是供游戏和具身仿真开发者学习的简单示例。** 同伴能看见窗边的蓝色终端和门边的琥珀色终端。模拟玩家可以确认预览，也可以说“停”。确认成功只在内存里记一条记录。示例用手写的小向量和模拟的异步复核服务，不需要模型、服务器、账号或网络。

## 离线运行

在源码根目录用 Python 3 和 .NET 10 SDK 运行。第一条命令只跑 C#，第二条加跑 Godot 4.8 并逐项比对六个结果。可把最后一个 `godot` 换成 Godot 控制台程序的路径。只跑 Godot 时，在第二条命令后加 `--godot-only` 即可跳过 .NET。

```sh
python examples/coordination/run.py
python examples/coordination/run.py --godot godot
```

[运行脚本](../examples/coordination/run.py)在 `.artifacts` 下的临时目录构建，并为 Godot 单独创建无窗口工程。任一检查失败都会返回错误。

| 操作 | 预期结果 |
| --- | --- |
| “扫描门边那台琥珀色终端” | 颜色和位置指向同一台，只显示预览，不调用复核服务。 |
| “停” | 立即撤销凭据。迟到的点击不能确认。 |
| “扫描琥珀色终端”，没有服务或没有分享许可 | 两台的位置得分相同，不发送请求，请玩家说清楚。 |
| 同一句话，接上模拟服务 | 异步回调返回排名第一的选项，只生成新预览。 |
| 模拟玩家确认，随后重复提交 | 写一条记录，拒绝第二次提交。 |
| 确认前终端离开视野 | 拒绝过期选择。 |

示例实际输入为英文。表中是对应的中文意思。

## 接入自己的游戏

1. 让 `Observe` 采集角色[当下能看见且有权使用的对象](PERCEPTION.zh-CN.md)。同一个世界共享 `InteractionSession`，每个角色各用一份 `Perception` 和 `ReviewCoordinator`。每次采样递增序号。场景改变时更新 `revision`，复用对象 ID 时递增 `generation`。用这一帧构造 `TurnContext`，Godot 直接使用帧里的对应字段。
2. 先让 `Ask` 在本地处理原话。示例只复核至少有两个可选目标的歧义请求。保留全部合格目标，真实 ID 留在游戏内，只提供允许公开的标签。让[场景属性](SCENE-REFERENCE.zh-CN.md)和标签向量逐一对应原始选项。`AttributeEvidence` 和 `SceneReference` 只能合计一票。分数不足或意见不同时可请求复核，证据无效就不给预览。
3. 回到游戏主线程再调用 `Finish`、`Confirm` 和 `Settle`，每一步都重新采样。旧任务返回空值时保留最新界面。只有玩家明确按下当前预览的确认键才调用 `Confirm`。确认和结算都要复查权限。人工接管、卸载场景或权限变化时立即作废。实际效果由游戏独立授权、执行和核验。上线前在自己的场景里实测取消、遮挡和重复提交。示例不能直接驱动物理执行器。

## 换用自己的模型

用快速的本地 `string → float[]` 编码函数替换 `Encode`。示例用 `ReviewVote.Cosines` 比较本次请求文本和每个选项的标签向量，向量按原始选项顺序排列。最低分 9000 代表余弦相似度 0.90，领先幅度 1000 代表领先第二名 0.10。请用自己的样本校准，同一模型不能重复计票。耗时的编码放在工作线程预计算，丢弃过期结果。

本地两票一致时无需服务。要启用复核，为每个已验证的本机代理进程创建一个客户端。每次启动代理都生成新凭证，通过私有通道传给客户端。取得许可后单独传入已脱敏的文本。省略这份文本就不会调用服务。以下代码沿用示例中的函数。

```csharp
using var client = new LoopbackReviewClient(verifiedPort, capability);
var shown = await TerminalReview.ProposeAsync(turns, Observe, input, localEncoder.Encode, client, approvedText);
```

```gdscript
var client := Client.new()
root.add_child(client)
var ready := client.configure(verified_port, capability)
var shown := await propose(input, Callable(local_encoder, "encode"), client if ready else null, approved_text)
```

客户端只连接[本机复核代理](REVIEW-CLIENTS.zh-CN.md)。由代理选择[本地 GGUF](LOCAL-REVIEW.zh-CN.md)、[局域网模型或 HTTPS API](REVIEW.zh-CN.md)。服务商密钥留在受信任的服务端，不能放进游戏或存档。示例回调只用来验证接线流程，不能代表模型的判断能力。
