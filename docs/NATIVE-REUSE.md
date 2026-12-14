# Reuse the Windows x64 Unity runtime for GameCue AI 0.8.0

[简体中文](NATIVE-REUSE.zh-CN.md) · [Local review](LOCAL-REVIEW.md) · [Build from source](TESTING.md)

The 0.8.0 review host requires the 22 DLLs from the 0.7.0 Windows x64 CPU kit. A fresh MSVC build can have a different digest even when the source has stayed the same. Use this optional path to keep the approved runtime and package the current Unity SDK with it.

## Local inputs

Run from the repository root in PowerShell with Python 3.11 or later and Unity 2022.3 on Windows x64. Use the original 0.7.0 ZIP. The script does not download, install or publish anything. This path works without an MSVC toolchain or a vendor directory.

```powershell
$editor = 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe'
$kit = 'dist/0.7.0/Unity/GameCueAI-Unity-Windows-x64-0.7.0.zip'
python -B tests/unity_native_reuse.py
python -B scripts/unity_native.py --editor $editor --reuse-0.7.0 $kit --compile-only
python -B scripts/unity_native.py --editor $editor --reuse-0.7.0 $kit --check
```

The first build stages a new `.artifacts/unity-native-0.8.0` directory. It verifies the assets and compiles the current C# SDK and smoke test. The `--check` command verifies the trusted build again and runs inference under the editor's x64 Mono runtime. To build and run the probe in one step, omit `--compile-only` on a fresh build. Inspect `reports/SHA256SUMS.txt` and, after inference, `reports/mono.log`.

Use `--output` for a fresh destination if the default already exists. Supply the same directory when checking. The default is four CPU threads. Set `--threads` from 1 to 8 when creating the overlay. Checking preserves the recorded setting. Omitting `--reuse-0.7.0` selects the original vendor and compiler workflow.

## What the script verifies

- The SHA-256 of the entire input ZIP must be `87ae34d62ae9d70fe933b3b4b639572b07ba4daea0a557116a853f6f4ac0d31d`. The [script](../scripts/unity_native.py) checks this before reading the ZIP directory.
- The byte digests of `native/unity_binding.cpp`, `runtime.cpp`, `runtime.hpp` and `sources.json` must match the 0.7.0 source release. The source ZIP used to record these pins has SHA-256 `7e187410ccfdc09fb722dd4359a1d8e7b75896db95636a37a6750e51e7a3ec9a`. This checks source correspondence. The script does not recompile C++.
- Only the approved DLLs, BGE and Qwen GGUF files, and five dependency notices are copied. The DLL manifest must match the [review host's pin](LOCAL-REVIEW.md#verify-the-native-release-before-packaging). Both model hashes and four license hashes come from [sources.json](../native/sources.json). The OpenMP notice has a separate pin.
- The build regenerates the model manifest and third-party summary and copies the current `LICENSE`, `NOTICE` and `AUTHORS.md`. A failed build leaves no published overlay.

The overlay contains only `Assets` and build records. To assemble the complete local ZIP with the current SDK, prepare `dist/0.8.0/com.lsm.gameai-0.8.0.tgz` using the [developer package workflow](TESTING.md), then run `python scripts/package_unity_kit.py` and `python scripts/package_unity_kit.py --check`. Pass `--native` to both commands for a custom overlay directory. If the native sources or dependencies change, review the runtime again before updating any pin.
