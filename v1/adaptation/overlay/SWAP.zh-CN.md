# 先看换模计划，再离线构建

[English](SWAP.md) · [构建与部署](ADAPT.zh-CN.md) · [编码器配方](autofit/ENCODER.zh-CN.md) · [剧情工作进程](autostory/README.zh-CN.md)

把**来源可信的模型数据**放进 `Developer/Models`。Windows 可双击 `swap.cmd`，也可在 `Developer` 目录使用 Python 3.11 或更新版本。默认只读，不建缓存、不启动模型或外部工具、不拟合分类器，也不改动 `Builds/active.json`。原来的 `adapt.cmd` 和 `adapt.py` 仍可直接自动构建。

```powershell
python -I -X utf8 -B -S swap.py
python -I -X utf8 -B -S swap.py --apply
python -I -X utf8 -B -S swap.py --verify
```

规划与构建使用相同选项。下面用独立目录、院门二选一配方和原始精度试跑，先看判断，再填充缓存，最后切换候选并核验。

```powershell
$project = @('--state', 'GateBuild', '--recipe', 'autofit/gate/recipe.json', '--precision', 'keep')
$plan = python -I -X utf8 -B -S swap.py @project --json | ConvertFrom-Json
$plan.decisions.encoder | Select-Object input, decision, wouldTrain, wouldCalibrate, developmentVectors
python -I -X utf8 -B -S swap.py @project --cache-only
python -I -X utf8 -B -S swap.py @project --apply
python -I -X utf8 -B -S swap.py --state GateBuild --verify
```

| 模式 | 行为 |
| --- | --- |
| 默认或 `--plan` | 查看模型、各角色依赖和训练缓存。加 `--json` 可把私有报告输出到标准输出。 |
| `--cache-only` | 允许按需量化、拟合、检查、写缓存，保留当前候选。 |
| `--apply` | 由原构建器重新核对输入。完整交付目录通过检查后才切换。 |
| `--verify` | 校验当前候选、缓存凭据和 SDK 兼容性，忽略 Models。 |
| `--refresh` | 复检已保留但检查过期的部分，需要时更新交付目录，忽略 Models，不拟合。 |

计划反映检查当时的输入。计划返回码 0 表示检查完成，还要看 `prerequisites` 中缺少的工具和待实测项目。返回码 1 表示输入、文件完整性或检查条件未通过。遇到阻断时不能将已列出的部分结果当作放行结论。

## 如何看计划

- 系统按 SHA-256 判断文件身份。改名不影响复用，相同内容只计一次。即便向量等宽，不同编码器也独立判断。提交编码器时，请一次放入**全部要保留的编码器**。若只换其他角色，可沿用当前编码器。出现 `retainedRecipeNotChecked` 表示本次没有检查它的项目配方。
- 默认读取 `Project/recipe.json`，缺少时使用驿站示例。`Project/profiles.json` 按原模型摘要指定前缀等选项。显式指定 `--profiles` 时，文件中的每个键都必须匹配本次输入。`--models`、`--state`、`--tools`、`--kit`、`--threads` 和 `--precision` 沿用[原构建说明](ADAPT.zh-CN.md)。各目录保持分离，工具、配置和脚本放在 Models 之外。
- `shape=declared` 表示按元数据推算，向量规格须由适配器实际运行后确认。缺少池化方式时可能显示 `probe_shape`。浮点模型等待量化时，`inspect_after_quantization` 的 `trainingRequired` 为 null，表示尚不知道转换后的摘要。先运行 `--cache-only`，再查看基于实际转换结果和向量规格的计划。
- `developmentVectors` 统计训练及校准所需的不同文本。每个任务分别检查分类器和各语言的阈值。`wouldTrain` 列出需要拟合的小分类器，`wouldCalibrate` 列出需要重新校准的任务和语言。模型、前缀、适配器或线程数变化会影响向量复用。标签顺序及训练数据会影响分类器。校准样本、拦截词和停止词会影响相应语言的阈值。
- `repackage` 表示分类器和阈值已有缓存，仍需生成配置文件或导出。改变场景绑定、预留时间或兼容的接口版本时可能走这条路径。`projectedSeal` 是根据已校验缓存计算的候选摘要。只有角色及其顺序匹配且当前交付目录校验通过时才显示 `delivery.decision=verified_active`。其他组合留到构建时检查。
- 所有分类器和阈值封存后才读取验证集。完整命中时，计划会检查验证集路径、摘要和向量缓存。正式构建会重放验证集，报告错误激活次数。仅修改验证集不会触发拟合或校准。盲测 `test` 文件始终不打开。

### 文件不全时怎么判断

`requiredVectors` 只统计需要拟合或校准的部分。比如缺少一条训练向量时，可能同时看到 `developmentVectors.missing=1` 和 `requiredVectors.missing=0`。这时可以继续使用已经校验的分类器与阈值。缺少验证向量仍需重新编码。工具目录里同时有引擎和运行库时，即使命中全部缓存，也先看 `prerequisites.cpuEncoder`。当前交付目录通过校验，并不能保证换过的工具可用。

导出的分类头丢失，或整份交付目录缺失，可以不训练直接重建。目录存在但部分文件损坏时，构建会中止。若只丢失了向量规格记录，编码器重新探测后会对比留存向量再提交。拦截规则实际改变了校准样本的判定时，只重算对应任务和语言的阈值。启用新配置前会复查本次读取过的项目配置与配方文件。若有人在构建时改动了这些输入，保存最终版本后再执行一次。整个过程不读取盲测文件。

## 兼容性与恢复

系统依据文件内容和能力声明识别各厂商的模型。编码器是否可用取决于本地适配器对实际 GGUF 架构、池化及张量布局的支持，向量宽度上限为 2,048。元数据检查通过仍需实测。剧情模型使用单独核验的 Qwen2 契约和固定摘要的工作进程。GC09 和 GCG1 用 .NET 10 SDK 分别检查。其他格式需要受信任的适配器。整个流程无需联网下载，也不会从 Models 导入插件或执行脚本。

保管好本地状态目录。发现 SQLite 活动日志或损坏的缓存记录时会停止计划。遇到 `build_busy` 请等写入结束。`cache_busy` 也可能来自上次意外退出。确认没有进程仍在写入后，使用同一组输入执行 `--cache-only`，让 SQLite 自行恢复，再查看计划。保留所有日志文件。若完整性校验失败，保留原目录并检查，在新的 `--state` 中用可信输入重建。构建失败时可能已留下校验通过的缓存，当前指针保持原样。要撤回一次已成功的切换，请选用以前的状态目录，或重新提交上一组模型和配方。部署前在项目副本中验收交付目录。

运行 `python -I -X utf8 -B -S checks/check_swap_plan.py` 可执行离线回归测试，测试使用合成向量，不加载真实模型。
