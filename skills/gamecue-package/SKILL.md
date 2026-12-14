---
name: gamecue-package
description: "Build and verify local GameCue AI release archives, a Godot Asset Library add-on or an offline Windows player. Use for packaging, bundle contents, license files and release checksums. 适用于 GameCue 本地打包、导出与发行包校验。"
---

# Package a local GameCue build

Identify the requested archive, source revision and target platform. Work from a trusted full GameCue source checkout with Python 3.11+. Use an isolated clean copy and fresh output paths. The developer packer replaces same-version archives and may include existing optional packages in the checksum list. Keep previous releases untouched.

Run only the requested path. Stop on the first failed command. Keep the work local. Obtain separate authorization before downloading tools or weights, installing dependencies, signing, tagging, publishing or contacting a store. Skip distribution of assets with unresolved rights.

## Godot add-on only

For the lightweight editor install, match the filename to `Directory.Build.props`. Check that the ZIP contains only the `addons/gamecue_ai/` tree, including the required notices, with no project settings or model weights.

```sh
python tests/store_addon.py
python scripts/store_addon.py --output .artifacts/GameCueAI-Godot-Store-0.7.0.zip
```

With an authorized local Godot 4.8 console executable in `$engine`, run `python tests/store_addon.py --engine $engine` for the extra blank-project check. Distinguish static checks from an engine run.

## Developer archives

Require the .NET 10 SDK and an unused `dist/<version>/` path. Run the compiled test executable directly. For a full release check, also follow the repository's [CI workflow](../../.github/workflows/ci.yml).

```sh
dotnet restore GameCueAI.sln --configfile NuGet.Config
dotnet build GameCueAI.sln --no-restore -c Release
dotnet tests/GameAI.Tests/bin/Release/net10.0/GameAI.Tests.dll
python tests/package_assets.py
python tests/store_addon.py
python scripts/package.py
python tests/package_release.py
```

Verify the Unity tarball and the tools, Godot, Store, demo, Fit and benchmark ZIPs against `dist/<version>/SHA256SUMS.txt`. Preserve the measured sources alongside historical evidence. Never regenerate benchmark data to repair a packaging failure.

## Windows player

Use the [bundling guide](../../docs/BUNDLING.md) for the reference game. Confirm the verified Godot 4.8 Windows x64 console executable, `.artifacts/vendor/windows.tpz` and the required Godot notices already exist. The following PowerShell commands exercise the authored-content tier. The final step runs the exported executable again from a fresh extraction.

```powershell
$engine = (Resolve-Path '.artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe').Path
python scripts/export_windows.py --engine $engine --tier offline --output dist/windows-scripted
python tests/verify_player.py --player dist/windows-scripted/GameCueAI.exe --tier offline
python scripts/package_player.py dist/windows-scripted --tier offline --output dist/windows-scripted.zip
Get-FileHash -Algorithm SHA256 -LiteralPath dist/windows-scripted.zip
```

For a requested `intent` or `generate` player, first verify the native runtime, exact model hashes, bindings and redistribution notices. Use a fresh directory per variant and pass the same explicit `--tier` and `--storage` to all three Python commands. If prerequisites are missing, identify the blocked variant. Never silently substitute another tier.

Inspect the archive list for credentials, saves, private prompts, logs, caches and unapproved weights. Report archive path, bytes, SHA-256, tier, checks actually run and unresolved dependencies. A checksum only verifies bytes against a trusted reference.
