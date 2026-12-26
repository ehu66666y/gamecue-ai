# 换模型后在样例里试演

[English](BINDING.md) · [角色表演](../README.zh-CN.md) · [准备模型](../../SWAP.zh-CN.md)

在可信的完整 `Developer` 目录运行下列命令，使用 Python 3.11 或更新版本。普通构建仍保留内置动作模型和原版剧情程序的校验值。要试自己的模型，请在生成**新样例**时指定剧情、动作或两者。生成样例时不会运行模型，也不会改动已安装的游戏。

## 用新剧情模型试演《第三声铃》

如果已有验证通过的 `GameCueStory`，把这个文件夹的本机绝对路径赋给 `$story`，把可信构建记录里的清单 SHA-256 赋给 `$pin`，把 Godot 4.8 控制台程序路径赋给 `$godot`。在 Windows x64 上运行

```powershell
$project = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine godot --out $project --story $story --manifest-sha256 $pin
if ($LASTEXITCODE) { throw '样例生成失败' }
& $godot --path $project -- "--story=$story"
```

启动时省略最后的 `--story`，角色仍按本地习惯表演。若启用了后台审核，等页面显示就绪后按 **1**，在台词中途按 **Esc**。按 **H** 占用右手，再按 **1**。这次台词应继续，右手保持不动。审核程序缺失或校验失败时也会保留对白，跳过动作。

## 选择手势审核方式

**两种引擎都支持下列构建选项。** 使用时将它们与 `--story`、`--manifest-sha256` 一起传给 `build.py`。生成样例不会自动启动后台程序。

| 额外构建选项 | Godot / C# 后台接口 | 审核内容 |
|---|---|---|
| 不加选项 | `start` / `Start` | 原始票据 |
| `--accent` | `start_accent` / `StartAccent` | 用简短描述询问这一刻是否适合用候选手势强调 |
| `--delivery FILE --delivery-sha256 HASH` | `start_directed` / `StartDirected` | 在上述描述后按语气标记补充表演提示 |

只试 [Accent](../accent/README.zh-CN.md) 时，在第一条构建命令末尾加 `--accent`，换一个新输出目录即可。指定语气表会自动启用 Accent，也可以同时写明 `--accent`。候选手势、打断时机和可见姿势的确认仍由游戏决定。本地习惯模式不会使用语气表。

下面沿用上文的 `$story` 和 `$pin`，创建一张摘要已知的五行表，用同一份输入生成两套样例。《第三声铃》第一句使用 `emphatic`，渡船示例使用 `clear`。

```powershell
$table = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid() + ".gcvm")
$bytes = [Text.Encoding]::ASCII.GetBytes("GCVM1`nclear`t-`nemphatic`t+`nfirm`t-`nintent`t-`nrelieved`t?`n")
$file = [IO.File]::Open($table, [IO.FileMode]::CreateNew)
try { $file.Write($bytes, 0, $bytes.Length) } finally { $file.Dispose() }
$tablePin = 'af0c5284d53abe2854acaf904e916e0a4f14e3681cdff42010ac13a8c0978331'
$review = @('--story', $story, '--manifest-sha256', $pin,
            '--delivery', $table, '--delivery-sha256', $tablePin)
$project = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid())
$ferry = Join-Path $env:TEMP ("Ferry-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine godot --out $project @review
if ($LASTEXITCODE) { throw '第三声铃生成失败' }
python -ISB -X utf8 performance/sample/build.py --engine unity --out $ferry @review
if ($LASTEXITCODE) { throw '渡船生成失败' }
foreach ($sample in $project, $ferry) {
    $receipt = Get-Content -Raw -LiteralPath (Join-Path $sample 'binding.json') | ConvertFrom-Json
    if ($receipt.review -ne 'directed' -or $receipt.delivery.sha256 -ne $tablePin -or
        $receipt.story.manifestSha256 -ne $pin) { throw '绑定结果不符' }
}
```

用 `& $godot --path $project -- "--story=$story"` 启动《第三声铃》，或按下文调用渡船的辅助类。这两种新模式会在 `binding.json` 的 `review` 字段记录 `accent` 或 `directed`。后者还会记录表的格式、摘要和行数。

换成自己的表时，使用 [build_table.py](../delivery/build_table.py) 生成的 GCVM1 文件和另行确认的可信摘要。文件使用 ASCII，以 `GCVM1` 和 LF 换行开头，接着是 1–4096 行 `标记<TAB>提示<LF>`。标记由 1–32 个 `[A-Za-z0-9_.-]` 字符组成，按 ASCII 顺序严格递增，匹配时区分大小写。`+` 提示语气活泼、重音鲜明，`-` 提示语气轻柔克制，`?` 或未命中时不补充提示。带 BOM、使用 CRLF、重复标记、摘要不符或末行缺少 LF 都会在创建工程前被拒绝。

## 从同一次换模结果绑定剧情和动作

以下命令读取自己管理的 `Builds`，也适用于其中一个角色沿用上次模型的情况。操作期间保持构建目录不变，迁移样例时另存已确认的摘要。

```powershell
$state = 'Builds'
$check = python -ISB -X utf8 swap.py --verify --state $state --json | ConvertFrom-Json
if ($LASTEXITCODE -or $check.status -ne 'verified') { throw '请先验证选中的构建' }
$active = Get-Content -Raw -LiteralPath (Join-Path $state 'active.json') | ConvertFrom-Json
if ($active.digest -ne $check.digest -or !$active.roles.story -or !$active.roles.motion) { throw '需要同一份已验证的剧情和动作模型' }
$ready = (Resolve-Path -LiteralPath (Join-Path $state $check.ready)).Path
$story = Join-Path $ready 'GameCueStory'
$motion = Join-Path $ready 'Godot/addons/gamecue_reader/gesture_weights.gd'
$pair = @('--story', $story, '--manifest-sha256', $active.roles.story.manifest,
          '--motion', $motion, '--motion-sha256', $active.roles.motion.source)
$project = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine godot --out $project @pair
if ($LASTEXITCODE) { throw '样例生成失败' }
& $godot --path $project -- "--story=$story"
```

只换动作时，仅传 `--motion` 和 `--motion-sha256`。文件可以是原始 141 字节 GCG1，也可以是 `swap.py` 生成且未经编辑的 Godot 常量文件。两种输入都使用那 141 字节的 SHA-256。生成器只提取并检查模型数据，再为所选引擎生成新代码，不执行覆盖包中的脚本。生成的样例包含所选动作权重，分享前请核对授权。

## 在 Unity 渡船样例中使用

沿用上一步的 `$pair` 生成 Unity 样例，再按照[渡船接入步骤](../README.zh-CN.md)操作。使用后台审核时保持 **Local Only** 关闭。

```powershell
$ferry = Join-Path $env:TEMP ("Ferry-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine unity --out $ferry @pair
```

无论选择哪种剧情审核方式，宿主都只需调用一次生成的辅助类，传入文件夹绝对路径。若 `starting` 为假，请核对目录、清单和摘要。多句台词复用同一个 worker，等 `worker.Ready` 为真后再传给 `ferry.Begin`。加载失败时查看 `worker.Error`，离开场景时调用 `worker.Close()`。

```csharp
var worker = new LSM.GameAI.StoryWorker();
bool starting = GameCueSamples.GameCueStoryBinding.Start(worker, storyDirectory);
```

## 校验范围

生成器调用开发包的[离线验证器](../../autostory/README.zh-CN.md)，把摘要写入 `binding.json`，并把启动校验写入生成的源码。样例不记录原始路径，也不复制剧情程序和 GGUF。启动时先检查清单。若换过剧情模型，还要检查 GCS1 记录。客户端校验程序本身，后台程序校验资产。即使两个模型使用同一份适配程序，记录不符也会在启动前停止审核。

指定语气表后，生成器把已核验的标记和提示符转义后写入源码。后台启动前，运行时会复核表的格式和 SHA-256。标记中请勿放入私密信息，分享前检查生成的源码。运行时无需原始表文件、编写提示时的语气描述或编码模型。编辑 `binding.json` 无法改变程序中的校验值。

运行目录应来自可信来源，启动时保持其内容不变。更换模型后重新验证并生成新样例。避免仅从待验证的目录中获取可信摘要。绑定通过只能确认文件和接口，请用相同台词与打断时机比较表演结果。

运行 `python -ISB -X utf8 performance/sample/check_binding.py` 可用合成数据做隔离检查。加上 `--engine $godot` 可在本地习惯模式下做无界面启动测试，加上 `--dotnet (Get-Command dotnet).Source` 可用 .NET 10 编译并验证生成的 C# 辅助类。测试不会启动剧情程序。
