# Shipping offline models / 随游戏交付模型

[English](#english) · [简体中文](#简体中文) · [Verification / 验收记录](VERIFICATION.md) · [Licenses / 授权](LICENSE-GUIDE.md)

## English

The player extracts one folder and opens `GameCueAI.exe`. No model manager, account, loopback server or additional setup is required. In a model build, Godot loads a native extension, checks local files and warms the providers on a worker thread. The scene can already answer with authored text. Closing the game cancels work, joins workers and releases the models.

### Build the reference Windows x64 game

Run these commands at the root of the source repository. The reference build uses Python 3.11+, [Godot 4.8 stable for Windows x64](https://github.com/godotengine/godot-builds/releases/tag/4.8-stable), Visual Studio C++ x64 tools, the Windows SDK and the VC143 redistributable directory. Extract the portable Godot editor under `.artifacts/godot-4.8/`. The official standard Windows x64 editor ZIP has SHA-256 `a7e86c1dcbf8a1846f5f26c3d35a2bdd222459b5fc74c52f13f4422941e38001`.

Review [pinned inputs](../native/sources.json) and the [third-party notices](../native/THIRD-PARTY.md). Only the explicit `--fetch` command downloads missing inputs, approximately 1.9 GB for the full build. Omit that line when the assets are already available. The ordinary check and the game do not download anything. Existing files with wrong digests cause a failure.

Keep `Licenses/LICENSE`, `Licenses/NOTICE` and the third-party license files with the game. Apache-2.0 covers the original GameCue AI work. See the [distribution checklist](LICENSE-GUIDE.md) for separate model and runtime terms.

```powershell
$engine = (Resolve-Path '.artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe').Path
python scripts/prepare_vendor.py --fetch
python scripts/prepare_vendor.py
python scripts/build_native.py --engine $engine
python scripts/export_windows.py --engine $engine --output dist/windows-full
python tests/verify_player.py --player dist/windows-full/GameCueAI.exe
python scripts/package_player.py dist/windows-full --output dist/windows-full.zip
```

Each export and player ZIP needs a new destination. The archive tool launches a fresh extraction and checks it before moving the ZIP to its final path. It deliberately corrupts a copy of the embedding cache **only in an isolated, newly created user profile**. The semantic tests are calibrated for the two reference models and the ferry scene. Adjust the test corpus when changing models or story content.

### Choose the distribution

| Config | Contents | Trade-off |
| --- | --- | --- |
| `--tier generate` | Qwen2.5 0.5B + BGE + authored lines | Full default. Two providers can be resident. |
| `--tier intent` | BGE + lines | Smaller. Answers stay within the approved script. |
| `--tier offline` | Only authored content | No native AI library or weights. Skip `build_native.py`. |
| `--storage packed` | Weights embedded in the game EXE | First start creates a verified cache for native file access. Keep DLLs beside the game. |
| `--storage sidecar` | Weights in `gamecue/` beside the EXE | Direct reads and integrity checks without a second weight copy. Ship the whole folder. |

For smaller deployments apply the same tier to `prepare_vendor.py`, `export_windows.py`, `verify_player.py` and `package_player.py`. The storage flag belongs to the last three. Use `--threads 1` through `--threads 8` when exporting. The default is four CPU threads. The shipping game does not benchmark hardware or download missing tiers.

```powershell
python scripts/export_windows.py --engine $engine --tier intent --storage sidecar --output dist/windows-small
python tests/verify_player.py --player dist/windows-small/GameCueAI.exe --tier intent --storage sidecar
python scripts/export_windows.py --engine $engine --tier offline --output dist/windows-scripted
python tests/verify_player.py --player dist/windows-scripted/GameCueAI.exe --tier offline
```

### Replace a model or runtime

Use a compatible GGUF chat model with an embedded chat template. The embedding backend must return a pooled vector for each string. A tokenizer or architecture mismatch needs a different adapter. Test memory, latency, prompt language, thresholds, output limits and distribution rights for each replacement. The bundled adapter uses CPU inference, 1,536 tokens of chat context and 512 for embeddings.

```powershell
python scripts/export_windows.py --engine $engine --chat models/chat.gguf --intent models/labels.gguf --licenses models/notices --output dist/custom-game
python scripts/bundle_models.py dist/custom-pack/gamecue --runtime custom --chat models/chat.onnx --storage sidecar
```

The second command creates files and a manifest only. It does not provide an ONNX runtime. For another Godot backend register `GameCueAI.configure_local(generator, embedder)`. For C# implement `IBundleRuntime` and supply verified asset locations to `GameBundle.OpenAsync`. See the shared contract below. No engine may use model text as executable code.

### Use your own Godot project

1. Copy [the addon](../godot/addons/gamecue_ai/README.md) to `res://addons/gamecue_ai/`, enable it and prepare localized packs. Load the pack at scene entry.
2. For the tested Windows binding, copy `.artifacts/native/runtime/gamecue.gdextension` and the DLLs into the addon's `native/` folder **in a staging copy**. Keep the extension descriptor's resource path unchanged.
3. Run `bundle_models.py` with your staging project's `gamecue/` as the new destination. Use `--chat`, `--intent` or both. Include `*.json,*.gguf` in the Godot export filter. For sidecar mode keep `bundle.json` inside the project and the weight files in `gamecue/` beside the exported executable.
4. Use the [reference export script](../scripts/export_windows.py) for the file list. Put the app-local runtime DLLs beside the exported EXE. Include all required engine, library and model notices. Verify on a clean machine. Shipping only the EXE omits dependencies.
5. For a new platform, build or integrate a target-native adapter. A Windows DLL cannot run on a phone. Test actual storage, thermal behavior and lifecycle before promising mobile performance.

## 简体中文

**玩家只要完整解压并双击游戏。** 开发时把权重、推理库、事件内容和说明一起打包。启动时游戏自己校验、加载、预热。加载完成前可以正常操作和阅读保底台词。关闭游戏会取消任务，等待后台工作结束并释放模型。

### 在 Windows x64 重建

每种玩家包均附 `Licenses/LICENSE` 和 `Licenses/NOTICE`。模型版另附 `Licenses/THIRD-PARTY.md` 及实际依赖的许可。正式发行时请保留整个许可目录，按[发行核对表](LICENSE-GUIDE.md)复核替换过的依赖。

按上方英文段落的第一组 PowerShell 命令依次执行。开发机使用 Python 3.11 以上、官方 Godot 4.8 标准版、Visual Studio C++ x64 工具、Windows SDK 和 VC143 Redist。开发机所需工具不需要装到玩家电脑。编辑器 ZIP 的官方摘要和目录见上方。脚本只提取导出模板中的 Windows x64 release 文件。

| 步骤 | 作用 |
| --- | --- |
| `prepare_vendor.py --fetch` | 开发者主动下载缺失的[固定输入](../native/sources.json)，完整版约 1.9 GB。离线构建可提前放入 `.artifacts/vendor/`，同名错误文件不会被静默覆盖 |
| `prepare_vendor.py` | 只读校验 SHA-256。两种权重、模板、CPU 库、头文件与声明总计 18 项 |
| `build_native.py` | 用 Godot 生成的 C 接口和本机 C++ 工具构建 `GameCueNative`，提取指定的 [llama.cpp b13171 CPU 库](https://github.com/ggml-org/llama.cpp/releases/tag/b13171) |
| `export_windows.py` | 在临时副本内组装，默认内嵌两个模型，不污染源码工程。输出需为新目录 |
| `verify_player.py` | 隔离玩家数据，检查首次加载、第二次缓存命中、中英文问答和三级上限。仅在临时目录破坏测试副本并确认修复 |
| `package_player.py` | 保存 ZIP 前重新解压并启动验收。输出需为新文件，脚本不上传任何内容 |

三个档位沿用同一套调用。`generate` 同时加载生成与向量模型，`intent` 仅加载向量模型，`offline` 不带推理库，可跳过原生库构建。准备素材、导出、验证和压包要传一致的 `--tier`。导出可指定 `--threads 1` 至 `--threads 8`，默认 4。自动策略按可用能力选档，不自动测算手机性能。

### 游戏内资源与缓存

- **内嵌 packed**。将 `res://gamecue/bundle.json` 和两个 GGUF 导入内嵌 PCK。首次运行以 1 MiB 为单位写入 `user://gamecue/<sha256>.gguf.part-<进程号>`，校验完整后再改名。原生运行时通过真实文件路径读取权重。完整版额外占用 517,872,672 字节，语义版额外占用 26,472,640 字节。缓存损坏时可从游戏内重建。升级后旧摘要的缓存不会自动消失，正式游戏应按自身版本策略清理不用的缓存。
- **同目录 sidecar**。清单仍放在游戏内，权重放在 EXE 旁的 `gamecue/`，直接读取并校验，无第二份权重缓存。移动或删除这些文件会让对应档位不可用。不要只替换模型文件而保留旧清单。
- **可用性**。`bundle_status.state` 可能为 `offline`、`warming`、`ready` 或 `failed`。`bundle_ready` 返回每个模型的加载结果，单项失败时另一项仍可工作。没有适配器或清单时直接使用预写内容。不要让存档流程等待模型。缺少引擎依赖或完整的原生运行库可能阻止正常启动，发布前必须测完整目录。
- **运行时预算**。示例聊天上下文 1536 token，编码器 512 token。默认每次 48 个生成 token，2.5 秒总时限。渡口示例对中文问法使用 0.60 余弦阈值和 0.10 领先差，通用默认值为 0.72 和 0.05。更换模型或语种后应重新评估误匹配。

### 新项目与换模

1. 在自己的 Godot 项目中安装[插件](../godot/addons/gamecue_ai/README.md)，添加各语言 JSON。启动时加载对应包，发言时复制事件、填入玩家输入并调用 `run_cue`。
2. 复制构建产物 `.artifacts/native/runtime/` 中的 DLL 与 `gamecue.gdextension` 到工程副本的 `res://addons/gamecue_ai/native/`。按上方换模命令调用 `bundle_models.py` 创建 `gamecue/`。仅替换渡口示例的模型可直接用 `export_windows.py --chat ... --intent ... --licenses ...`，替代权重须附许可文件目录。
3. 导出过滤器包含 `*.json,*.gguf`。使用同目录模式时只把清单放入工程。让导出目录包含 `gamecue.dll` 及全部相关 DLL，按[导出脚本](../scripts/export_windows.py)复制许可和依赖。将整个目录交给测试人员，不能只发 EXE。
4. 当前聊天适配器需要受支持的 GGUF 和可用的聊天模板，向量模型需要正确分词和池化。不同框架可通过 `configure_local` 或 `IBundleRuntime` 接入。清单里的 `runtime` 只标识运行时，不执行同名文件或自动安装组件。换模型后要重测场景、内存、时延、语言和分发条件。内置验收问题针对默认渡口样例。
5. Android 需提供匹配 ABI 的原生库并处理 APK 中的压缩资源。iOS 需把目标端运行库随应用构建签名。需真实路径的后端应把资源提取到应用私有目录，再校验并启动。低配手机优先只发第二档或第一档，实测后台恢复、热降频、来电打断、内存压力与低电量表现。当前没有 Android 或 iOS 成品包。

## Shared bundle contract / 跨引擎清单

```json
{
  "version": 1,
  "runtime": "llama.cpp",
  "storage": "packed",
  "threads": 4,
  "intent": {
    "file": "intent.gguf",
    "bytes": 26472640,
    "sha256": "5a88d266870fbd27c6f329df60de80e2d4cf3bbd5e6f080bd5c1b2e5abb12039"
  },
  "generate": {
    "file": "generate.gguf",
    "bytes": 491400032,
    "sha256": "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
  }
}
```

```csharp
using LSM.GameAI;
using System.Threading;
using System.Threading.Tasks;
using UnityEngine;

public static class AiBootstrap
{
    public static async Task<GameAIClient> StartAsync(
        TextAsset manifest, string extractedDirectory, IBundleRuntime backend, CancellationToken stop)
    {
        var bundle = JsonUtility.FromJson<GameBundle>(manifest.text);
        return await bundle.OpenAsync(extractedDirectory, backend,
            onFailure: (role, error) => Debug.LogWarning(role + " / " + error.GetType().Name),
            token: stop);
    }
}
```

The host owns the native backend. Use `new GameAIClient()` until startup completes. `OpenAsync` checks the manifest and each local file before invoking `LoadIntentAsync` or `LoadGeneratorAsync`. A failed role drops out independently. Invalid manifest settings and cancellation propagate to the host. The loader does not unpack engine-specific archives. Keep the manifest in a trusted game package. SHA-256 checks integrity against that manifest and does not authenticate a package that an attacker can replace.

宿主管理原生后端和资源提取。加载期间用 `new GameAIClient()` 提供保底，加载成功后替换客户端。`OpenAsync` 检查清单和各项文件，再调用 `LoadIntentAsync`、`LoadGeneratorAsync`。单项失败会降级，清单配置错误与取消由宿主处理。退出游戏前取消请求并释放底层资源。SHA-256 只能说明文件与清单一致，对外分发前还要保护清单和构建来源。
