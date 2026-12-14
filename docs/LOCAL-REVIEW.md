# Local GGUF review on Windows x64

[简体中文](LOCAL-REVIEW.zh-CN.md) · [Review host and request format](REVIEW.md) · [SDK files](../packages/com.lsm.gameai/README.md)

Use this optional provider when a trusted .NET 10 review host should keep inference on its own CPU. The host calls `GameCueUnity.dll` directly. It loads no HTTP client for the model and needs no Unity editor, model server, cloud account or API key. The game still uses the authenticated loopback interface described in the [host guide](REVIEW.md). The smoke test below starts no listener.

## Prepare the files

The tested combination is the **Windows x64 CPU SDK with Qwen2.5-0.5B-Instruct Q4_K_M**. Use a dedicated copy of the extracted SDK, preserving both `Assets/Plugins/x86_64` and `Assets/StreamingAssets/gamecue/generate.gguf`. The managed Unity package alone omits these files. Use a local fixed drive, absolute drive-letter paths, and a directory writable only by trusted operators. The host rejects network shares, reparse points and a configured `GGML_BACKEND_PATH`.

The adapter verifies the model header, byte count and SHA-256 before opening it. It pins the **22 Windows x64 DLLs from the 0.7.0 CPU SDK**, including GameCueUnity ABI 1, llama.cpp b13171, OpenMP and the CPU backends. A kit reusing those exact files works too. Extra, missing, modified or separately rebuilt DLLs fail verification. Keep the SDK directory separate from general Unity plugins. No PATH edits are needed. Stop the host before replacing files.

In PowerShell, change the first line to the extracted kit's `Assets` directory. These variables apply to the current process and its children.

```powershell
$assets = 'C:\GameCueSDK\Assets'
$env:GAMECUE_REVIEW_ENABLED = '1'
$env:GAMECUE_REVIEW_PROVIDER = 'local'
$env:GAMECUE_REVIEW_NATIVE_DIR = Join-Path $assets 'Plugins\x86_64'
$env:GAMECUE_REVIEW_GGUF = Join-Path $assets 'StreamingAssets\gamecue\generate.gguf'
$env:GAMECUE_REVIEW_GGUF_SHA256 = '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'
$env:GAMECUE_REVIEW_GGUF_BYTES = '491400032'
$env:GAMECUE_REVIEW_THREADS = '2'
$env:GAMECUE_REVIEW_CONCURRENCY = '1'
```

### Other local weights

`GGUF_SHA256` is mandatory. Only the exact Qwen digest shown above has a built-in byte count. For another trusted model, set `GGUF`, `GGUF_SHA256` and `GGUF_BYTES` to the new file's absolute path, independently verified digest and exact byte count. Keep the same verified runtime. Other weights have not been tested here. Check all of the following before deployment.

- Use one decoder-only instruction GGUF supported by the llama.cpp b13171 CPU build. Exclude split weights, filenames containing `-of-`, embedding models and models that require separate adapters.
- The embedded tokenizer and chat template must support `llama_chat_apply_template` with one system message, one user message and the assistant generation prompt. The complete prompt plus five output tokens must fit 1,536 tokens. The native host loads the model and performs a short warm-up before opening the listener.
- Test greedy decoding on your public labels. The model must return a single option letter from `A` through `J` as offered, optionally followed by a period, and reach an end-of-generation token within the native budget. A reasoning preamble, tool call, incomplete answer or explanation cannot select an action. Check actual memory use, startup time, deadlines and refusal behavior on the target CPU.

### Verify the native release before packaging

This optional PowerShell check computes the same manifest digest without loading the DLLs. Sort the filenames ordinally. Hash the UTF-8 lines `name size uppercase_SHA256` joined with LF and no final newline. Compare against the published release checksums independently. A mismatch calls for investigating the files. The host has no runtime override for this pin.

```powershell
[string[]]$files = [IO.Directory]::GetFiles($env:GAMECUE_REVIEW_NATIVE_DIR, '*.dll')
if ($files.Count -ne 22) { throw 'Expected 22 DLLs' }
[Array]::Sort($files, [StringComparer]::Ordinal)
$lines = foreach ($file in $files) {
    $item = Get-Item -LiteralPath $file
    "$($item.Name) $($item.Length) $((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash)"
}
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $digest = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($lines -join [char]10))
    $hex = [BitConverter]::ToString($digest).Replace('-', '')
    if ($hex -ne '51A589FAE03DE7086CF35D48281C28B012CB2F729BC0974ECD3558D504C08100') { throw 'DLL manifest mismatch' }
    $hex
} finally { $sha.Dispose() }
```

## Run the optional smoke test

From a source checkout with the .NET 10 SDK, run the following commands in the configured PowerShell session. This test specifically requires the Qwen file above. It sends synthetic requests directly to the broker and never needs a token.

```powershell
dotnet restore tests/GameAI.Review.LocalSmoke --configfile NuGet.Config
dotnet build tests/GameAI.Review.LocalSmoke -c Release --no-restore
dotnet tests/GameAI.Review.LocalSmoke/bin/Release/net10.0/GameAI.Review.LocalSmoke.dll
```

The test checks file validation, two different targets, ambiguity, refusal, English and Chinese confirmations, cancellation, deadline expiry, exclusive use and reopening after shutdown. Deliberate aborts can make llama.cpp print `compute status: 1` to stderr. Check the final pass line and exit code. Investigate that message during ordinary uncancelled requests.

To check the actual packaged process too, prepare the [published host](REVIEW.md) and run `python tests/GameAI.Review.Tests/published_host.py .artifacts/review-host --native`. This separate check starts temporary IPv4 loopback listeners with fresh capabilities and submits a synthetic request. It reads `GAMECUE_REVIEW_NATIVE_DIR` and `GAMECUE_REVIEW_GGUF` and fixes the expected digest to the tested Qwen file. It checks authentication, target selection and replay rejection. It never selects a network provider.

To run the actual broker, provide a fresh private `GAMECUE_REVIEW_TOKEN` through the trusted supervisor and follow [the startup instructions](REVIEW.md). Set `GAMECUE_REVIEW_ENABLED=0` and restart to disable review.

## What a result means

The small model can copy example JSON. This adapter instead gives it a compact multiple-choice question in Chinese for `zh` locales and English otherwise. Only text and public labels enter the question. Local rank, internal IDs and game state stay out. Common refusals, quoted or hypothetical instructions and standalone confirmations can cause an early abstention. These checks can also decline a legitimate request.

For a preview, the decoder must select the same candidate twice with different letters. It can abstain or request clarification. Disagreement between candidates leads to clarification. An invalid or unfinished answer leaves the caller on its local fallback. The broker validates the resulting JSON against the offered IDs. A successful review has `source=gguf` and `reason=ok`. A deadline expiry returns `source=local`, `decision=abstain` and `reason=timeout`.

Keep the candidate list short and use distinct, self-contained labels. The protocol allows eight choices. In synthetic eight-choice checks the 0.5B model asked for clarification on one clear request and failed to finish a valid answer on another. A preview can still be wrong. Require explicit player confirmation and recheck current permissions, revision and game state before acting.

The native context is 1,536 tokens, with at most five generated tokens per pass. Long inputs can exceed the context even when the request fits the wire limits. CPU threads default to two and accept 1–8. Set concurrency to one. Cancellation signals the native lease and discards late output. The slot remains occupied until native work stops. Shutdown waits for active work before releasing the decoder and verified files.
