# Windows x64 故事进程

[English](README.md)

本次修复覆盖随包提供的 CPU 版 StoryWorker 和 AutoStory 适配器。在系统代码页为 936 的 Windows 电脑上，原版程序安装在英文目录时，可以从中文工作目录正常启动。把程序与资产一起移到中文目录后，即便工作目录只含 ASCII 字符，原版仍会返回 `fail<TAB>assets`。

## 如何加载

旧代码把完整的 UTF-8 路径传给 b13171 的 `ggml_backend_load`。[source.py](source.py) 先按 SHA-256 核对两份 0.9.7 源码，再应用补丁。通过现有校验并完成 CPU 评分后，进程用 `LoadLibraryExW` 按完整 Windows 路径加载选中的 CPU DLL，核对模块名和句柄，保留该引用直到进程退出。交给 ggml 的只有预先核准的 ASCII 文件名。默认 DLL 搜索范围仍限于系统目录，进程的工作目录保持原样。

进程持有程序目录、`assets` 目录和已校验文件的句柄，拒绝这些位置上的重解析点。适配器原本已有目录保护。模型加载、推理、取消、超时和宿主退出监控沿用原实现。

## 离线复建与测试

使用 Windows x64、Python 3.11 或更新版本、在 Visual Studio 注册的 MSVC 14.44.35207 x64 工具链、Windows SDK 10.0.26100.0 和 Windows PowerShell。准备原版 0.9.7 的 `GameCueStory` 目录以及 [inputs.json](inputs.json) 列出的 b13171 头文件。脚本核对定位工具和所用编译工具的微软签名，校验输入文件摘要，在隔离目录内构建。整个过程无需安装依赖。

在仓库根目录运行下面的命令，按本地情况替换三个示例路径。输出目录应位于输入目录之外，且尚未创建。验证报告放在纯 ASCII 父路径下，便于对照原版行为。父路径含 Unicode 字符时也可以运行，报告会记录 `asciiBaseline: false`。

```powershell
$story   = 'D:\GameCue\0.9.7\GameCueStory'
$headers = 'D:\GameCue\b13171\include'
$out     = 'D:\GameCue\rebuild-01'

python -B .\v1\worker\build.py --story $story --headers $headers --out $out --repeat
python -B .\v1\worker\verify.py --story $story --release $out --report "$out\verified.json"
```

`--repeat` 在不同目录各构建两次，逐字节比较同一程序的两份输出。生成的 `GameCueStory`、`StoryAdapter.exe` 和 `build.json` 位于同一层。标准包保留全部 22 个资产和 8 份声明的原始字节，只更新可执行文件、配套的 SHA-256 文件和清单里的程序摘要。请通过宿主使用父进程 PID 和匿名管道启动 StoryWorker。

| 文件 | SHA-256 |
| --- | --- |
| `GameCueStory/StoryWorker.exe` | `f9d92404184b8b11a94189d7654a7b7b4311b6a490607b65001a9c7356f25d16` |
| `GameCueStory/manifest.json` | `67d6cbc599d1da21c1a16662cd1d24c741cd1a6a5995583d19983302396bac87` |
| `StoryAdapter.exe` | `00e65d069ce26f3db4e2f5e6937c2dc3c12921d45c42502c87aed42a1fa19ab5` |

生成 Developer 工具包时，先对两份原始源码条目调用 `v1.worker.source.install(files)`，再应用其他改动。同一版工具包需配套提供新适配器，同步宿主引用的摘要，保留历史结果中的原版摘要。

## 验证范围

[verify.py](verify.py) 在临时副本里执行真实推理，前后各核对一次新旧包的完整清单。短请求覆盖英文、空格、中文和混合 Unicode 安装路径，也覆盖工作目录里放有全部同名无效文件的情况。脚本还会检查取消、1 毫秒超时、后续请求恢复、错误帧、宿主退出，以及 5 次保持文件大小不变的 DLL 或权重单字节改动。系统允许创建目录符号链接时，会再检查指向完整资产的 `assets` 链接能否被拒绝。若无权限或文件系统不支持，报告会写入对应的 Windows 错误和 `tested: false`。

适配器测试把随包核准的 Qwen 权重复制成 `story.gguf`，配上对应的 `GCS1` 摘要文件。验证范围限于这些权重的加载和一条英文短请求。其他模型、更多提示语言和延迟分位数需要另行评估。
