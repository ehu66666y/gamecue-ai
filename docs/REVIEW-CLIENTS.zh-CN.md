# 原生审核客户端

[English](REVIEW-CLIENTS.md) · [审核服务配置与协议](REVIEW.zh-CN.md)

游戏对当前指令拿不准时，可信宿主可以把这一轮交给独立服务复核。普通游玩无需启动服务或提供凭据。两个客户端都不会自行启动进程、扫描端口或选择模型，只会向 `http://127.0.0.1:<端口>/v1/review` 发送 POST 请求。是否访问局域网或云端由审核服务决定。

可信的进程管理器应在每次启动审核服务时生成新的 32 字节随机令牌，确认监听端口确实属于预期进程，再通过私有通道把端口和令牌交给宿主。端口范围为 1–65535。令牌编码为 64 个小写十六进制字符，至少包含 8 种不同字符。不要把令牌写入项目、场景、编辑器面板、命令行、游戏包、存档或日志。服务商密钥只交给审核服务。玩家能检查自己电脑上的进程，使用付费云端模型时，应把审核服务和可信宿主部署在自己控制的服务器上。

发送玩家文本前先征得同意，只提交脱敏后的当前一句和公开选项。每轮用 `c1` 至 `cN` 代替对象编号，真实映射留在宿主。客户端不会附带角色摘要、场景对象编号、聊天历史或操作凭证。下方示例只演示通信。

## C# 8 与 Unity 2022.3 Mono

运行库面向 .NET Standard 2.1，无需额外安装包或引用 Unity 模块。用 `new LoopbackReviewClient(verifiedPort, capability)` 建立客户端，在同一个审核进程的生命周期内复用，结束时调用 `Dispose()`。客户端实现 `IReviewTransport`，请求会复制候选数组。

```csharp
using System;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using LSM.GameAI;

static class ReviewExample
{
    public static Task<ReviewReply> AskAsync(IReviewTransport client, CancellationToken stop)
    {
        using var random = RandomNumberGenerator.Create();
        var nonce = new byte[16];
        random.GetBytes(nonce);
        string id = BitConverter.ToString(nonce).Replace("-", "").ToLowerInvariant();
        var request = new ReviewRequest(id, 12, "帮我把窗边那把伞拿来。", "zh-Hans", 1800,
            new[] {
                new ReviewChoice("c1", "门边的伞", "bring", 1),
                new ReviewChoice("c2", "窗边的伞", "bring", 2)
            });
        return client.ReviewAsync(request, stop);
    }
}
```

端口或令牌不合法会抛出 `ArgumentException`。候选数组为 `null` 或超过八项时，构造请求会失败。主动取消调用方的令牌会抛出 `OperationCanceledException`。本地截止时间已过时返回弃权，原因为 `timeout`。仅预览建议的 `ChoiceId` 有值。

## Godot 4.8

在可信的运行时脚本中添加节点，每次审核服务启动后调用一次 `configure`。配置失败会清除旧令牌。重新配置会取消当前请求。节点离开场景树也会取消当前请求并清除令牌。

```gdscript
extends Node

const ReviewClient := preload("res://addons/gamecue_ai/review_client.gd")
var client := ReviewClient.new()

func connect_broker(port: int, capability: String) -> bool:
	if not client.is_inside_tree():
		add_child(client)
	return client.configure(port, capability)

func ask() -> Dictionary:
	return await client.review({
		"id": Crypto.new().generate_random_bytes(16).hex_encode(),
		"revision": 12, "lang": "zh-Hans", "deadlineMs": 1800,
		"text": "帮我把窗边那把伞拿来。",
		"choices": [
			{"id": "c1", "label": "门边的伞", "kind": "bring", "rank": 1},
			{"id": "c2", "label": "窗边的伞", "kind": "bring", "rank": 2}
		]
	})
```

每个节点同时只处理一轮。忙碌时再次调用会收到本地弃权，原因为 `limit`。`client.cancel()` 会关闭连接，让等待中的调用收到原因为 `cancelled` 的本地弃权。只有预览建议包含 `choiceId`。即使游戏暂停，截止时间仍按单调时钟计算。

## 收到结果后

请求 JSON 最多 32 KiB，服务返回的精简结果最多 512 字节。客户端只接受 HTTP 200 和未压缩的 JSON，要求请求编号与整数修订号一致，拒绝未知字段、重复键、转义写法和嵌套结构。预览只能选取本轮提供的候选项。异常时保留本地判断，客户端不会重试或跟随重定向。

玩家叫停、切换角色、改口或关闭场景时，立即撤回旧预览。显示新建议前再次确认当前角色、修订号、时限和可用选项。真正执行前仍需玩家重新确认，由游戏端核对权限和场景状态。请求发给上游之后再取消，已经发生的调用仍可能计费。

## 本机验证

从项目根目录运行 `python tests/review_transport.py`，需要 .NET 10 SDK。可用下列命令把本机已有的引擎加入测试。

```powershell
python tests/review_transport.py --editor $UnityExe --godot $GodotConsoleExe
```

测试会为每个运行时启动一个关闭模型调用的真实审核服务和一个临时 IPv4 回环测试服务，检查发送字段、错误令牌、异常响应、重定向、字节上限、超时、取消和连接关闭。无需模型或服务商账号。
