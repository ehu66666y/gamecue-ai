# 让本地嵌入模型识别游戏里的选项

[English](ENCODER.md) · [中英文驿站配方](example.json)

GameCue 保留原模型的权重，用你的例句训练几个小分类器。玩家问「自行车坏了找谁修」，游戏可以据此选中修车师傅那句预写台词。控制任务也只返回建议，是否确认、何时让角色行动，仍由游戏决定。

## 先跑一次驿站示例

使用 Windows x64 和 Python 3.11 或更新版本的标准库。完整开发包的 `../Tools/engine` 中有 Godot 4.8 稳定版主程序，`../Tools/native` 中有配套的 GameCue CPU 原生运行库。轻量源码包需另备这两项工具。两个版本都需自备来源可信的本地模型和配方，把工具与模型放在不同目录。

进入 `encoder.py` 所在目录。将环境变量 `GAMECUE_ENCODER` 指向一个嵌入模型 GGUF 文件，`GODOT_CONSOLE` 指向 Godot 程序，`GAMECUE_NATIVE` 指向含 `gamecue.gdextension` 的目录。示例默认占用两个 CPU 线程。

```powershell
$tools = @('--engine', $env:GODOT_CONSOLE, '--runtime', $env:GAMECUE_NATIVE)
$state = Join-Path $env:LOCALAPPDATA 'GameCueAI/Station'
$fit = @('fit', '--source', $env:GAMECUE_ENCODER, '--state', $state, '--recipe', 'example.json')
$report = python -I -B encoder.py @fit @tools | ConvertFrom-Json
$model = $report.models[0]
if (-not $model.seal) { throw $model.error }
$model | Select-Object status, dimension, pooling, encoded, vectorHits, trained
$saved = @('--artifact', (Join-Path $state $model.artifact), '--seal', $model.seal)
python -I -B encoder.py predict @saved @tools --source $env:GAMECUE_ENCODER --task station.ask --language zh-CN --text '自行车坏了找谁修？'
python -I -B encoder.py @fit
```

最后一条命令省去了工具路径。数据不变时，预期状态为 `reused`，命中 48 条向量，新编码 0 条，文件摘要保持一致。新增文本缺少向量时，需要重新提供两条工具路径。查询新句子会使用已核验的模型和工具，命中停止词时直接返回保底选项。查询历史不会落盘。

可重复指定 `--source`，一次处理多个模型。程序按完整文件的 SHA-256 区分模型。改文件名后仍能复用，同维度的另一份模型会单独训练。浮点模型与已经量化的模型都按原样读取。某个模型无法运行时，该条目会标为 `failed` 或 `blocked`，其余模型继续处理。只要有一项失败或受阻，命令行退出码为 1。

## 第二次运行会做什么

| 变更 | 实际工作 |
| --- | --- |
| 模型内容不变，换位置或改名 | 核验缓存，用已有向量重新计算验证结果 |
| 换模型、输入前缀、适配器或线程数 | 单独编码和训练，保留以前的结果 |
| 只改一个任务的训练文本或标签 | 仅补算缺少的向量，重训该任务的分类头，重新校准各语言 |
| 改校准例句、拦截词或停止词 | 保留分类头，只重算受影响语言的阈值与复核策略 |
| 只改场景绑定或 Godot 预留耗时 | 用新绑定或新预算生成配置 |
| 只改独立验证数据 | 在固定模型后重新评分，分类头和阈值保持不变 |

`trained` 和 `calibrated` 分别列出重训和重新校准的任务，同一任务可以同时出现。`reused` 表示分类头和各语言策略均已复用。向量计数按去重后的输入字符串统计。私有 SQLite 缓存保存归一化向量、分类头、校准策略和完整性校验值。`artifacts/` 下的导出文件用内容摘要命名，请独立保存返回的 `seal`。某条缓存损坏时，程序会停止处理对应模型。可换一个空的状态目录重建，保留旧目录以便核查。

向量可能携带原始例句的信息。导出文件包含游戏选项、保底台词、拦截词和训练后的权重，分享前请检查内容。完整性校验用于发现损坏或误放的记录，缓存目录应由你自己管理。

## 换成自己的游戏

从 [example.json](example.json)、[中文对话](example/desk.json) 和 [英文对话](example/desk.en.json) 开始。Fit v1 每个配方支持 1 至 32 个任务。每个任务包含 2 至 8 个游戏选项，各语言保持相同的 ID 和顺序。对话使用独立的保底 ID，控制任务选择 `idle` 或 `stop` 作为保底。配方引用本地相对 JSON 路径。像 [train.json](example/train.json) 那样，为每句输入指定稳定的 ID、语言和期望选项。

* 默认每种语言、每个标签至少准备两条例句。程序按任务和样本 ID 的固定哈希顺序，分组留出四分之一用于校准，四舍五入且至少一条。也可以在任务里另指定 `calibration` 文件，此时 `train` 全部用于训练。两份数据均需覆盖所有语言和标签。每个任务实际用于拟合的样本上限为 512 条。
* 另准备一份独立的 `validation` 文件，覆盖全部标签。任务内各数据集的 ID 和规范化后的句子不能重复。验证文本也不能出现在其他任务的开发数据里。程序先固定分类头与阈值，计算文件摘要，再读取验证集。单改验证标签不会改变摘要。程序不打开配方的 `test` 文件，它可以不在本机。读取任务数据前，程序会检查所有任务，拒绝将盲测路径用于其他数据，或把验证路径用于场景、训练、校准。
* 分类器在 L2 归一化向量上做类别均衡的岭回归。有三个或更多标签时，三个 int8 分类头分别判断完整选项、是否选择保底、非保底目标。程序针对每种语言校准领先分差和复核策略。错误给出非保底建议计 5 分，漏掉一条有效请求计 1 分。控制任务的第二个分类头不能单独推翻一次拒绝。选模型只看 `calibration`，独立的 `validation` 按任务和语言记录错误数与错误激活数。

模型需要指令前缀时，用 `--profiles` 指定 JSON 文件，键为模型完整的小写 SHA-256。配置值形如 `{"prefix":"classification: ","pooling":"mean","dimension":768,"reserveUs":6000}`，前缀末尾的空格会保留。按模型发布者的说明设置，默认前缀为空。池化方式与维度只用于核对实际输出。支持均值池化（1）、CLS（2）、末词元池化（3）和 1 至 2048 维向量。Godot 默认预留 4,000 微秒，请按目标设备实测结果调整预算。这个参数不代表实测延迟。

## 只在行走与等待之间选择

[院门配方](gate/recipe.json)有两个选项。角色可以提议走到门口，也可以原地等待。`rest` 是保底，示例特意把它排在选项末尾。控制任务有 2–8 个选项，含一个指定的 `idle` 或 `stop` 保底。对话任务有 2–8 条路线，保底单独设置。

只有一个非保底选项时，工具用一个 int8 分类头直接分辨这两个选项。每种语言分别用校准集选择阈值。未过阈值、命中停止词或拦截词都返回保底。用未参与拟合和校准的例句查看 `validation.wrongActive`。这些例子用于演示流程，不能证明真实玩家的正确率。旧的多选任务仍使用三个分类头。可复用的旧任务不需要重训。

在本目录把前文拟合命令中的 `example.json` 换成 `gate/recipe.json`，预测时用 `--task yard.gate --language zh-CN --text '请往院门方向走。'`。Godot 里从[中文请求](gate/gate.zh.json)复制字段，添加 `input` 和当前的 `revision`，调用 `await GameCueAI.specialize(request, "auto", 32)`。保留玩家确认、实时目标与权限检查及独立停止操作。二选一没有第二个复核头，显式请求 `review` 会返回保底与 `reviewUnavailable`。

带有二选一任务的 Godot 导出会附加 [specialists.gd](addons/gamecue_ai/specialists.gd)。先复制匹配的插件，再合并导出目录，保留新版脚本。用 `adapt.py` 导出的 Godot 候选已包含它。使用前缀和自备宿主回调时，也要把这个脚本放入对应插件目录。原有多选任务的导出文件布局保持不变。

从开发包根目录运行 `python -X utf8 -I -B -S checks/check_adapt12.py` 做合成向量回归。加上 `--engine "$env:GODOT_CONSOLE" --addon Tools/addon` 可实测 Godot 4.8 的本地回调。将环境变量指向 Windows x64 控制台版，在同目录保留主程序。源码仓库可用仓库中的 `godot/addons/gamecue_ai` 路径代替 `Tools/addon`。脚本不加载真实权重。

## 接入 Godot

前缀为空时，可导出到一个新目录。

```powershell
python -I -B encoder.py export-godot @saved --out StationExport
```

驿站示例的导出内容只有 `gamecue/profile.json` 和 `gamecue/bundle.json`。在自己的游戏项目中放入对应版本的 GameCue 插件与原生运行库，将训练时使用的同一份模型放到 `gamecue/intent.gguf`。清单会核对文件大小和 SHA-256。导出游戏时带上 JSON 和 GGUF 资源。传入与训练配方一致的请求，调用 `await GameCueAI.specialize(request, "auto", 32)`，在游戏中处理保底、超时、撤销和行动确认。

有前缀时，可用 `predict` 查询，或通过 `GameCueAI.configure_specialists` 注册能补上相同前缀的宿主编码器，传入导出文件里的 `profile` 对象与对应模型摘要。普通 Godot 导出命令会拒绝忽略前缀。启动前，程序按照 [encoder_host.py](encoder_host.py) 的固定摘要核验引擎与运行库，然后在隔离的临时项目中执行。运行过程不安装工具、不下载权重，也不在模型附近寻找可执行文件。

可离线核对[五种编码器的院门实测记录](../checks/GATE.zh-CN.md)，也可用本地文件复现。
