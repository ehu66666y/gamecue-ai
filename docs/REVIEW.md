# Optional review of uncertain turns

[简体中文](REVIEW.zh-CN.md) · [Qualify a reviewer](REVIEW-QUALIFY.md) · [Local GGUF setup](LOCAL-REVIEW.md) · [HTTP reviewer instructions](../src/LSM.GameAI.Review/reviewer.txt)

Keep the game on its normal local path unless a turn needs a second opinion. A trusted host can send **one player utterance and up to eight public choices** to this separate .NET 10 process. It returns a suggested preview, a request to clarify or an abstention. There is no execution, confirmation, tool, arbitrary text or game-state write endpoint.

**Start with the offline checks.** No broker is required for ordinary play. Keep the broker, its bearer capability and all provider credentials out of game builds, save files, browser JavaScript and logs. For a commercial cloud key, run the broker on your own server next to the trusted game host. Anyone controlling the player's machine can inspect a process on it.

## Build and test

Use the .NET 10 SDK from the repository root. The project uses the SDK and shared frameworks only. These checks inject fake handlers and start temporary services on IPv4 loopback. They require no model, account, live provider or billed call.

```sh
dotnet restore tests/GameAI.Review.Tests --configfile NuGet.Config
dotnet build tests/GameAI.Review.Tests --no-restore -c Release
dotnet tests/GameAI.Review.Tests/bin/Release/net10.0/GameAI.Review.Tests.dll
```

The tools archive includes the host under `review-host/`. Keep its DLL, `.deps.json` and `.runtimeconfig.json` together and use the **ASP.NET Core Runtime 10** or a .NET 10 SDK. To reproduce this layout from source and run the Python standard-library process check, use these commands. The check tests missing settings, authentication, the disabled route and the exact reply using a new capability on a temporary port.

```sh
dotnet publish src/LSM.GameAI.Review -c Release --no-restore --no-self-contained -p:UseAppHost=false -o .artifacts/review-host
python tests/GameAI.Review.Tests/published_host.py .artifacts/review-host
```

Set process environment variables in a trusted supervisor. Generate a fresh 32-byte capability with a cryptographic random number generator for each broker process. Pass its 64 lowercase hexadecimal characters to the broker as `GAMECUE_REVIEW_TOKEN` and to the trusted caller through private IPC. For example, on .NET 10 the supervisor can use the following expression.

```csharp
string capability = Convert.ToHexStringLower(System.Security.Cryptography.RandomNumberGenerator.GetBytes(32));
```

Start the broker after preparing that environment. It accepts no credential or endpoint arguments. Wait for its startup line and check that this process owns the listener before sending the capability. Run this command from `review-host/` or the source build's `src/LSM.GameAI.Review/bin/Release/net10.0/` directory.

```sh
dotnet LSM.GameAI.Review.dll
```

With only the token configured, a valid request gets `source=local`, `decision=abstain` and `reason=disabled`. A missing or malformed capability prevents startup. Review requires both **`GAMECUE_REVIEW_ENABLED=1` and an explicit `GAMECUE_REVIEW_PROVIDER`**. Omitting the provider when enabled stops startup, even if credentials are present. Leave `ENABLED` unset or set it to `0` to disable review. Change settings by restarting the supervisor with a fresh capability.

## Choose one provider

All names in this table have the prefix `GAMECUE_REVIEW_`. The trusted operator chooses the provider, endpoint and model at startup. A request cannot change them. No automatic fallback calls another provider. Obtain permission to transmit the current utterance and public choices before enabling LAN or cloud review.

| PROVIDER | Required settings in addition to ENABLED and TOKEN | Reply source |
| --- | --- | --- |
| `local` | Follow [the Win64 GGUF guide](LOCAL-REVIEW.md) for the pinned runtime, model path and integrity checks. No HTTP model endpoint. | `gguf` |
| `lan` | `ENDPOINT` and `MODEL`. Use a preconfigured private OpenAI-compatible server or Ollama. | `lan` |
| `cloud` | `ENDPOINT`, `MODEL` and `API_KEY` for a trusted HTTPS Chat Completions service. Use your exact model or deployment ID. | `remote` |

For example, these are the non-secret settings for a private Ollama process on the same machine. Replace the model name with one already served by that process. Supply the random capability separately. This example requires no API key.

```ini
GAMECUE_REVIEW_ENABLED=1
GAMECUE_REVIEW_PROVIDER=lan
GAMECUE_REVIEW_ENDPOINT=http://127.0.0.1:11434/api/chat
GAMECUE_REVIEW_MODEL=your-local-model
```

For a hosted service, replace these non-secret example values, obtain consent and inject the private `GAMECUE_REVIEW_API_KEY` and a separate `GAMECUE_REVIEW_TOKEN` in the broker's environment. Never inherit a cloud key in the game process or in a different provider's configuration.

```ini
GAMECUE_REVIEW_ENABLED=1
GAMECUE_REVIEW_PROVIDER=cloud
GAMECUE_REVIEW_ENDPOINT=https://review.example.invalid/v1/chat/completions
GAMECUE_REVIEW_MODEL=your-deployment-id
GAMECUE_REVIEW_FORMAT=json_schema
```

- **Cloud.** Use the full HTTPS URL ending in `/chat/completions`, for example `https://review.example.invalid/v1/chat/completions`. This example address is deliberately unusable. Set `API_KEY` through the server's secret manager, separate from `TOKEN`. It is sent only as an upstream bearer. URLs with credentials, query strings or fragments are rejected. Model IDs may contain ASCII letters, digits and `._-/:@` up to 160 characters.
- **Private service.** Supply one literal IP address such as `https://192.168.1.20:8443/v1/chat/completions` or `https://10.0.0.5:11434/api/chat`. Only `127.0.0.1`, `10/8`, `172.16/12` and `192.168/16` are accepted. No DNS, discovery, proxy, cookies or redirects. Use a trusted certificate valid for the IP address. HTTPS may use `API_KEY`. Plain HTTP is allowed on `127.0.0.1` and, only with `ALLOW_INSECURE_LAN=1`, on the listed private ranges. **HTTP always rejects a key**, and other machines on an insecure network could read or alter the request. Keep HTTPS for deployments.
- **Protocol.** For Chat Completions, the default `FORMAT=json_schema` sends a strict schema and `max_completion_tokens`. Set `FORMAT=json_object` for adapters requiring JSON mode and `max_tokens`. For Ollama use exactly `/api/chat`, omit `FORMAT` and select a locally served model. The broker requests a schema with `num_predict` and rejects model names ending in `:cloud` or `-cloud` in LAN mode. Audit how your private service handles logging and forwarding. Its routing remains under its operator's control.
- **Privacy.** Remove private data before submitting the request. The provider sees the language, utterance, temporary choice IDs, labels, kinds, ranks and fixed instructions. The broker never forwards the request ID, revision, actor hash, deadline, loopback token, chat history, game IDs or save data as metadata. The broker does not log payloads, provider diagnostics or credentials. It blocks exact configured credentials in public fields, but cannot identify arbitrary personal data or another service's secrets.
- **Control text.** Recognizable instructions to override the reviewer, chat role markers, common withdrawals and standalone confirmations can stop a network request before dispatch with `reason=invalid`. Ordinary phrases can trigger this conservative check. Other injection attempts may pass it. The strict reply validator and the game's own checks remain necessary.

## Submit a review

Send native HTTP requests to `POST http://127.0.0.1:19772/v1/review`. Use exactly that IP and configured port in `Host`, `Content-Type: application/json` with UTF-8 and `Authorization: Bearer <capability>`. The server rejects browser origins, fetch metadata, query strings, compression, duplicate keys and unknown fields. There is no CORS support.

```json
{
  "id": "eab32ef18a6a4cedad91d777c5c659e1",
  "revision": 12,
  "lang": "en",
  "text": "Please bring me the umbrella by the window.",
  "deadlineMs": 1800,
  "choices": [
    { "id": "c1", "label": "Bring the umbrella by the door", "kind": "bring", "rank": 1 },
    { "id": "c2", "label": "Bring the umbrella by the window", "kind": "bring", "rank": 2 }
  ]
}
```

- Use a fresh 128-bit random `id` in 32 lowercase hex characters. `revision` is a nonnegative 32-bit signed integer. Optionally add `actorHash`, a session-scoped, keyed 64-character lowercase hex digest. Omit absent fields. Never send a stable account ID.
- `lang` is 1–35 ASCII letters, digits and hyphens in 1–8-character segments. `text` and labels are nonblank single lines up to 1,024 and 120 UTF-16 units respectively. The caller supplies remaining `deadlineMs` from 1 through 10,000 and enforces its own end-to-end deadline.
- With N choices (1–8), assign each of `c1` through `cN` and each rank 1 through N once. Rank 1 is the local favorite. Keep the ID mapping on the trusted host. Allowed kinds are `bring`, `visit`, `light`, `dialogue`, `inspect`, `follow`, `gesture` and `custom`.

A possible response follows. The broker echoes `actorHash` only when present. Only `preview` includes a `choiceId`.

```json
{"id":"eab32ef18a6a4cedad91d777c5c659e1","revision":12,"decision":"preview","choiceId":"c2","source":"remote","reason":"ok"}
```

Cancel the HTTP call on withdrawal, a changed utterance, revision or actor, or a closed scene. Invalidate the previous offer immediately. The [Unity and Godot clients](REVIEW-CLIENTS.md) omit `actorHash`. The broker cannot infer that a new request supersedes an older one. Match the original request, actor, revision, deadline and still-allowed choices before displaying a preview. Require a fresh player confirmation and authoritative game checks before any effect. A valid model suggestion may still be wrong, including under prompt injection. Never send a stop or confirmation to a model for authorization.

## Failure and cost limits

Keep the local outcome on transport or HTTP errors. HTTP 400/413/415 indicate invalid JSON or an unsupported body, 401/403 a capability or origin failure, 404/405 a wrong route or verb and 408 a slow upload. A valid review returns HTTP 200. `reason=ok` may include a deliberate model `abstain` or `clarify`. For `disabled`, `timeout`, `limit`, `replay`, `invalid` or `unavailable`, the response is always `source=local` and `decision=abstain`. Preserve the local safety checks and ask for clarification if needed.

| Variable after GAMECUE_REVIEW_ | Default | Allowed range |
| --- | ---: | ---: |
| PORT | 19772 | 1–65535 |
| BUDGET_MS | 4000 | 1–10000 |
| MAX_CALLS | 60 | 1–10000 per process |
| PER_MINUTE | 6 | 1–60 in a rolling minute |
| CONCURRENCY | 1 | 1–4 for network providers, exactly 1 for local GGUF |

The smaller of the request and server deadlines applies, including elapsed upload time. Input is capped at 32 KiB, the user message at 8 KiB and the final decision at 256 UTF-8 bytes. HTTP provider requests and responses are limited to 16 KiB each, with 256 requested generation tokens. An HTTP provider must return exactly one completed assistant message containing a JSON object with only `decision` and `choiceId`. The latter must be an offered ID for a preview or JSON null otherwise. Tool calls and truncated responses fail closed. The GGUF adapter uses a compact local prompt and maps its returned symbols to the same decisions.

Chat Completions must return one `choices` entry with `finish_reason="stop"`. Ollama must return `done=true` and `done_reason="stop"`. Both require a non-streaming `assistant` message with JSON in a string `content` field. Providers that add unsupported envelope fields, tools, refusal text or reasoning to that message fail closed. An HTTP disconnect or timeout cancels the upstream read and discards late results. It cannot guarantee that a remote service stops its own computation.

The broker reserves one attempt before dispatch, with no queue, retries or refunds on cancellation or failure. A dispatched ID stays spent until process exit. With `actorHash`, identical scoped input is also rejected for two seconds. Restarting resets these in-memory limits. Prices vary by model and token use, so configure a hard spending limit at the provider. Offline checks cover protocol and failure behavior. A particular provider's accuracy, latency and price require a separate evaluation.

### Private llama.cpp endpoints

The LAN Chat Completions adapter recognizes the optional numeric `timings` object returned by llama.cpp b13171. It checks the three token counts and any reported durations and rates, then discards them. Unknown fields, non-finite values or timing data in the hosted response contract still cause a local fallback. No timing counter can affect the permitted choices.

The [two-provider study](https://github.com/ehu66666y/gamecue-ai/tree/v0.8.0/benchmarks/providers08) used the same small Qwen model with a direct CPU call and an actual HTTP model server on loopback. Its prefix-cache comparison covers the two HTTP arms only. Run the same kinds of withdrawal, ambiguous reference and substitution tests on your own model. Keep credentials and player text outside public evidence.
