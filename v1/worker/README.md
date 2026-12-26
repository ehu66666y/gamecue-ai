# Windows x64 Story worker

[简体中文](README.zh-CN.md)

This build fixes startup under Unicode installation paths for both the bundled CPU worker and the AutoStory adapter. On a Windows host using code page 936, the original worker accepted a Chinese working directory when installed under an ASCII path. Moving the executable and assets to a Chinese path reproduced `fail<TAB>assets`, even with an ASCII working directory.

## How loading works

The previous call passed the full UTF-8 path to `ggml_backend_load` in b13171. [source.py](source.py) applies an exact delta to both pinned 0.9.7 sources. Once the existing checks and CPU scoring finish, `LoadLibraryExW` opens the selected CPU DLL by its full Windows path. The worker verifies its module handle by name, retains that reference for its lifetime and passes only the sealed ASCII filename to ggml. It keeps the system-only DLL search policy and leaves the working directory alone.

The worker holds handles to its executable directory, its `assets` directory and the verified files. It rejects reparse points on those entries. The adapter already held the directory handles. Model loading, inference, cancellation, deadlines and the parent watchdog use the original code.

## Rebuild and test offline

Use Windows x64, Python 3.11 or newer, MSVC 14.44.35207 with the x64 tools registered in Visual Studio, Windows SDK 10.0.26100.0 and Windows PowerShell. Supply the original 0.9.7 `GameCueStory` folder and the b13171 headers listed in [inputs.json](inputs.json). The builder checks Microsoft signatures on the locator and selected compiler tools, verifies the input hashes and uses private build directories. It installs no dependencies.

Run from the repository root. Adjust the three example paths and use a fresh output directory outside the inputs. An ASCII parent path lets the old executable serve as a control. A Unicode parent is supported and recorded as `asciiBaseline: false`.

```powershell
$story   = 'D:\GameCue\0.9.7\GameCueStory'
$headers = 'D:\GameCue\b13171\include'
$out     = 'D:\GameCue\rebuild-01'

python -B .\v1\worker\build.py --story $story --headers $headers --out $out --repeat
python -B .\v1\worker\verify.py --story $story --release $out --report "$out\verified.json"
```

`--repeat` requires byte-identical builds of each executable in two separate directories. The builder places `GameCueStory`, `StoryAdapter.exe` and `build.json` side by side. The stock package keeps all 22 assets and eight notice files byte-for-byte. Only the executable, its SHA-256 sidecar and the worker digest in the manifest change. The host starts the worker with its parent PID and anonymous pipes.

| File | SHA-256 |
| --- | --- |
| `GameCueStory/StoryWorker.exe` | `f9d92404184b8b11a94189d7654a7b7b4311b6a490607b65001a9c7356f25d16` |
| `GameCueStory/manifest.json` | `67d6cbc599d1da21c1a16662cd1d24c741cd1a6a5995583d19983302396bac87` |
| `StoryAdapter.exe` | `00e65d069ce26f3db4e2f5e6937c2dc3c12921d45c42502c87aed42a1fa19ab5` |

For the Developer kit, call `v1.worker.source.install(files)` on the two original source entries before other edits. Supply the matching adapter and update live host pins in the same release. Preserve the hashes in historical results.

## What the check covers

[verify.py](verify.py) rechecks the input and output inventories before and after native inference in disposable copies. It compares a short choice across ASCII, spaces, Chinese, mixed Unicode and a separate working directory containing invalid namesakes of every asset. It tests cancellation, a 1 ms deadline, recovery, a malformed request, parent exit and five single-byte changes to DLLs and weights. It also tests an `assets` directory symlink where Windows allows its creation. Otherwise the report includes the Windows error and `tested: false`.

The adapter fixture uses the approved Qwen weights under the name `story.gguf` and a matching `GCS1` seal. The probe covers loader compatibility with those weights. It uses a short English request and makes no claim about new models, prompt languages or latency percentiles.
