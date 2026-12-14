# Native review clients

[简体中文](REVIEW-CLIENTS.zh-CN.md) · [Broker setup and wire format](REVIEW.md)

Use these clients when a trusted native game host needs a second opinion on an uncertain turn. Ordinary play needs neither a service nor a credential. Neither client starts a process or discovers a port. The only destination is `POST http://127.0.0.1:<port>/v1/review`. The broker controls all model selection and network access beyond loopback.

Have a trusted supervisor generate a fresh 32-byte random capability for each broker process. Verify that the expected process owns the listener, then pass its port and capability privately to the host. The port must be 1–65535. The capability is 64 lowercase hexadecimal characters with at least eight distinct digits. Never put it in a project, scene, inspector, command line, game build, save or log. Keep provider credentials on the broker. A player controlling the machine can inspect its processes. Keep a paid cloud integration on your own trusted server.

Obtain permission before transmitting player text. Supply only the current redacted utterance and public choice labels. Assign fresh aliases `c1` through `cN`, retain their mapping locally and send no actor hash, game object IDs, chat history or receipts. The examples below show the wire boundary only.

## C# 8 and Unity 2022.3 Mono

The managed package targets .NET Standard 2.1 and needs no Unity modules or additional packages. Construct the client with `new LoopbackReviewClient(verifiedPort, capability)`. Reuse it for that broker's lifetime and dispose it on teardown. It implements `IReviewTransport`. The request takes a copy of the choice array.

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
        var request = new ReviewRequest(id, 12, "Bring the umbrella near the window.", "en", 1800,
            new[] {
                new ReviewChoice("c1", "Umbrella by the door", "bring", 1),
                new ReviewChoice("c2", "Umbrella by the window", "bring", 2)
            });
        return client.ReviewAsync(request, stop);
    }
}
```

An invalid port or capability throws an `ArgumentException`. An absent choice array or more than eight choices is rejected at construction. Cancelling the caller's token throws `OperationCanceledException`. A local deadline returns an abstention with `Reason == "timeout"`. Only a preview can have a non-null `ChoiceId`.

## Godot 4.8

Add the node from a trusted runtime script. Call `configure` once per broker lifetime. A failed configuration clears previous credentials. Reconfiguration cancels the current request. Removing the node from the tree cancels it and clears its credentials.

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
		"revision": 12, "lang": "en", "deadlineMs": 1800,
		"text": "Bring the umbrella near the window.",
		"choices": [
			{"id": "c1", "label": "Umbrella by the door", "kind": "bring", "rank": 1},
			{"id": "c2", "label": "Umbrella by the window", "kind": "bring", "rank": 2}
		]
	})
```

The node allows one in-flight review. A second call returns a local `limit` abstention. `client.cancel()` closes the request and resolves its awaiter with a local `cancelled` abstention. Only previews include `choiceId`. Deadlines follow monotonic time, including while gameplay is paused.

## Handling replies

The transports cap outgoing JSON at 32 KiB and the broker's compact reply at 512 bytes. They accept HTTP 200 with uncompressed JSON, require the same request ID and integer revision, and reject unknown, duplicate, escaped or nested fields. A preview must name an offered choice. Errors produce a local abstention. Neither client retries or follows redirects.

Discard any pending offer immediately on stop, actor change, a revised utterance or a closed scene. Recheck the live actor, revision, deadline and permissions before displaying advice. A preview remains a suggestion. Require fresh player confirmation and authoritative game checks for every effect. Cancellation cannot refund an upstream call that has already started.

## Local verification

From the repository root, run `python tests/review_transport.py` with the .NET 10 SDK. Supply existing engine executables to include the two engine runs.

```powershell
python tests/review_transport.py --editor $UnityExe --godot $GodotConsoleExe
```

The harness starts a disabled broker and a temporary IPv4 loopback fixture for each runtime. It checks the transmitted fields, wrong credentials, malformed replies, redirects, byte limits, deadline expiry, cancellation and socket closure. It needs no model or provider account.
