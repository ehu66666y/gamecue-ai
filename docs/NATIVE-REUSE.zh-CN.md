# 为 GameCue AI 0.8.0 复用 Windows x64 Unity 运行库

[English](NATIVE-REUSE.md) · [本地复核](LOCAL-REVIEW.zh-CN.md) · [源码构建](TESTING.zh-CN.md)

0.8.0 本地复核程序要求使用 0.7.0 Windows x64 CPU 包里的 22 个 DLL。即使源码相同，用 MSVC 重新编译也可能得到不同的摘要。需要保留已核验的运行库并搭配当前 Unity SDK 时，可以显式启用复用模式。

## 准备与执行

在 Windows x64 上准备 Python 3.11 或更高版本、Unity 2022.3 和原始 0.7.0 ZIP，在仓库根目录用 PowerShell 执行。复用模式无需 MSVC 或 vendor 目录。脚本全程离线，不安装组件，也不发布文件。

```powershell
$editor = 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe'
$kit = 'dist/0.7.0/Unity/GameCueAI-Unity-Windows-x64-0.7.0.zip'
python -B tests/unity_native_reuse.py
python -B scripts/unity_native.py --editor $editor --reuse-0.7.0 $kit --compile-only
python -B scripts/unity_native.py --editor $editor --reuse-0.7.0 $kit --check
```

首次构建会校验资源并编译当前 C# SDK 和测试程序，成功后生成 `.artifacts/unity-native-0.8.0`。第二条构建命令用 `--check` 复查已有可信目录，再通过编辑器自带的 x64 Mono 运行真实推理。要一次完成构建和推理，可在首次构建时去掉 `--compile-only`。校验单在 `reports/SHA256SUMS.txt`，推理日志在 `reports/mono.log`。

默认目录已存在时，用 `--output` 指定新目录，复查时也传入该目录。默认使用 4 个 CPU 线程，可在首次构建时用 `--threads` 指定 1 至 8 个线程。复查沿用清单里的值。省略 `--reuse-0.7.0` 则沿用原来的 vendor 与本机编译流程。

## 校验内容

- [构建脚本](../scripts/unity_native.py)先校验整个 ZIP 的 SHA-256，必须等于 `87ae34d62ae9d70fe933b3b4b639572b07ba4daea0a557116a853f6f4ac0d31d`，通过后才读取包内目录。
- `native/unity_binding.cpp`、`runtime.cpp`、`runtime.hpp` 和 `sources.json` 必须与 0.7.0 源码包中的文件逐字节一致。记录这些摘要时所用源码包的 SHA-256 为 `7e187410ccfdc09fb722dd4359a1d8e7b75896db95636a37a6750e51e7a3ec9a`。此步骤核对源码对应关系，不重新编译 C++。
- 仅复制指定 DLL、BGE 和 Qwen 的 GGUF 文件及五份依赖许可。22 个 DLL 的汇总摘要必须与[本地复核程序](LOCAL-REVIEW.zh-CN.md)一致。两个模型与四份许可的摘要取自 [sources.json](../native/sources.json)，OpenMP 许可另有固定摘要。
- 重新生成模型清单与第三方说明，并复制当前仓库的 `LICENSE`、`NOTICE` 和 `AUTHORS.md`。新建过程中任何一步失败，都不会留下可被当成成品的目标目录。

该目录只含 `Assets` 和构建记录。要组合当前 SDK 并生成完整本地 ZIP，先按[开发包流程](TESTING.zh-CN.md)准备好 `dist/0.8.0/com.lsm.gameai-0.8.0.tgz`，再依次执行 `python scripts/package_unity_kit.py` 和 `python scripts/package_unity_kit.py --check`。自定义目录需在两条命令中都加上 `--native`。原生源码或依赖有变动时，先重新核验运行库，再决定是否更新固定摘要。
