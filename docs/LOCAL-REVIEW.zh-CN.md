# Windows x64 本地 GGUF 复核

[English](LOCAL-REVIEW.md) · [复核服务与请求格式](REVIEW.zh-CN.md) · [SDK 文件说明](../packages/com.lsm.gameai/README.md)

可信的 .NET 10 复核进程可以直接调用 `GameCueUnity.dll`，在本机 CPU 上完成推理。模型调用不经过 HTTP，也不需要 Unity 编辑器、模型服务、云账号或 API 密钥。游戏与复核进程之间仍使用[服务指南](REVIEW.zh-CN.md)中带认证的本机回环接口。下方的冒烟测试不会监听端口。

## 准备文件

已实测的组合是 **Windows x64 CPU 版 SDK 和 Qwen2.5-0.5B-Instruct Q4_K_M**。请使用完整 SDK 的独立解压副本，保留 `Assets/Plugins/x86_64` 和 `Assets/StreamingAssets/gamecue/generate.gguf`。单独的 Unity 托管包不含这些文件。请使用本地固定盘上的绝对路径，并限制只有可信维护人员可以改写该目录。复核进程会拒绝网络共享、符号链接等重解析点，以及设置了 `GGML_BACKEND_PATH` 的环境。

打开模型前，适配器会核对文件头、字节数和 SHA-256。另一份固定摘要覆盖 **0.7.0 CPU 版 SDK 的全部 22 个 Windows x64 DLL**，包括 GameCueUnity ABI 1、llama.cpp b13171、OpenMP 和各 CPU 后端。复用完全相同文件的套件也能通过检查。任何 DLL 增删、修改或单独重编都会导致校验失败。请把这组文件与其他 Unity 插件分开，无需修改 PATH。替换文件前先停止复核进程。

在 PowerShell 中将首行改成 SDK 的 `Assets` 目录。以下变量只影响当前进程及其子进程。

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

### 替换本地权重

`GGUF_SHA256` 必填，只有上面这份 Qwen 的精确字节数已内置。更换其他可信模型时，将 `GGUF`、`GGUF_SHA256` 和 `GGUF_BYTES` 分别改为新文件的绝对路径、独立核实的摘要和准确字节数，保留同一组已校验的运行库。其他权重尚未实测，部署前请逐项核对。

- 使用 llama.cpp b13171 CPU 版支持的单文件纯解码器指令 GGUF。排除分片权重、文件名含 `-of-` 的模型、嵌入模型及需要另加载适配器的模型。
- 内置分词器及聊天模板须支持 `llama_chat_apply_template`，能处理一条系统消息、一条用户消息和助手开始生成的标记。完整题面加五个输出词元须在 1,536 个词元内。原生进程会先加载模型并进行短预热，再开始监听端口。
- 用实际公开标签检查贪心解码。模型需从题面中给出的 `A` 至 `J` 选项里只回答一个字母，允许附加句号，并在原生生成预算内给出结束标记。前置思考过程、工具调用、残缺回答或解释文字均无法选中动作。在部署机器上实测内存消耗、启动时间、请求时限和拒绝表现。

### 打包前复核运行库

下列可选 PowerShell 检查只读取文件，不加载 DLL。先按文件名的序号顺序排列，再把每行 `文件名 字节数 大写SHA256` 用 LF 连接，末尾不加换行，计算 UTF-8 内容的摘要。请另与发布版清单逐项核对。出现差异时应检查文件来源，运行时无法覆盖此摘要。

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

## 可选冒烟测试

在已配置上述环境变量的 PowerShell 中，使用 .NET 10 SDK 从源码仓库根目录运行以下命令。此测试专门针对上述 Qwen 文件，使用合成请求直接调用复核模块，无需令牌。

```powershell
dotnet restore tests/GameAI.Review.LocalSmoke --configfile NuGet.Config
dotnet build tests/GameAI.Review.LocalSmoke -c Release --no-restore
dotnet tests/GameAI.Review.LocalSmoke/bin/Release/net10.0/GameAI.Review.LocalSmoke.dll
```

测试覆盖文件校验、两个不同目标、歧义、拒绝、中英文确认语、主动取消、超时、并发拒绝和关闭后重开。测试主动中止推理时，llama.cpp 可能在标准错误中打印 `compute status: 1`。请核对末尾的通过信息和退出码。若正常请求没有取消却出现此信息，需要进一步排查。

如需验证真实发布进程，先按[服务指南](REVIEW.zh-CN.md)生成发布目录，再运行 `python tests/GameAI.Review.Tests/published_host.py .artifacts/review-host --native`。这项独立检查会使用新令牌和临时 IPv4 回环端口，读取 `GAMECUE_REVIEW_NATIVE_DIR`、`GAMECUE_REVIEW_GGUF`，并按内置摘要核对上述 Qwen 文件。脚本用合成请求检查认证、目标选择和重复请求拦截，全程不会选用网络模型。

正式启动时，由可信宿主私下提供新生成的 `GAMECUE_REVIEW_TOKEN`，然后按[启动说明](REVIEW.zh-CN.md)运行复核进程。要停用复核，将 `GAMECUE_REVIEW_ENABLED` 改成 `0` 后重启。

## 如何理解结果

小模型容易照抄示例 JSON。适配器将复核任务改写成简短的选择题，`zh` 语言使用中文题面，其他语言使用英文题面。题目只包含玩家原话和公开候选标签，不包含本地排序、内部编号或游戏状态。遇到常见拒绝语、转述、假设或单独的确认语，适配器可能提前放弃建议。这种保守检查也可能挡掉有效请求。

要给出预览，模型必须在两次不同的字母分配中选中同一候选。它可以放弃建议或要求澄清。两次选中不同候选时会要求澄清。输出格式错误或未生成完整答案时，游戏保留本地结果。复核模块会再次校验 JSON 和候选编号。成功复核返回 `source=gguf` 和 `reason=ok`。超时则返回 `source=local`、`decision=abstain` 和 `reason=timeout`。

建议只送入少量候选，每个标签都应独立描述动作和目标。协议最多允许八项。八选一合成测试中，0.5B 模型曾对明确的请求要求澄清，也曾未能生成有效答案。即使给出预览，模型仍可能选错。真正执行前，游戏必须取得玩家明确确认，并重新核对当前权限、版本号和游戏状态。

原生上下文上限为 1,536 个词元，每轮最多生成 5 个词元。请求即使满足接口字节数限制，也可能超过上下文。CPU 默认使用两个线程，可设为 1 至 8。并发数请保持 1。取消会通知正在计算的原生会话，并丢弃迟到的输出。推理真正结束前仍占用该名额。进程关闭时会等当前任务结束，再释放解码器和已校验的文件。
