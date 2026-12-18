# 换一个模型，需要重做哪些工作

[English](ADAPT.md) · [给 AI 助手的操作步骤](skills/gamecue-models/SKILL.md)

Windows x64 完整开发包附带经过摘要核对的离线 CPU 工具。先解压到可写的短路径，例如 `D:\Cue`。准备本机 Python 3.11 或更高版本。如果要换台词指令头或动作参数，还需要 .NET 10 SDK。模型文件由开发者自己提供。轻量源码包不含 Tools 和可选的 StoryAdapter.exe。

1. 把来源可信的模型文件放进 `Developer/Models`。不用改文件名。模型和工具分开放，压缩包、分片、驱动和安装脚本不能放进去。
2. 双击 `Developer/adapt.cmd`。工具按内容识别角色，计算 SHA-256，检查依赖，只重做受影响的部分。第一次在新机器上可能需要多等一会儿。
3. 看窗口里的“可复制目录”。它相对于 `Developer/Builds`。打开其中的 `overlay.json` 核对选中的模型。先拷贝到测试工程，再用自己的场景验收。这个工具不会自动更改游戏、存档或已发出的玩家包。

**没有本项目的训练例句时，编码器先跑驿站示例。** 它可用来确认环境，不能代替你游戏里的任务。要识别自己的选项，将 `autofit/example.json` 和 `autofit/example/` 复制到 `Project/`，把复制的 JSON 改名为 `recipe.json`，用自己的标签和互不重复的训练、验证例句替换示例。以后只需更换模型文件。只改运行时的角色位置、物体实例和权限，无需训练。

如果配方声明了盲测文件 `test`，它可以不在本机。工具会先检查所有任务的路径，避免把任何盲测文件当作场景、训练、校准或验证数据读取。验证文件也不能被其他任务用作场景或训练、校准数据。单改验证例句时，即使复用了分类器和可复制目录，也要看本次的验证错误数。其中“错误激活”指选错了非保底选项。

## 自动判断的边界

| 放进去的内容或变更 | 适配器做什么 |
| --- | --- |
| 同一文件换名字 | 检查内容与缓存，重复内容只计一次 |
| 新的、可加载的单文件 GGUF 嵌入模型 | 量化前先检查向量维数是否超过 2,048。每份模型分别编码配方文本，拟合任务分类器并校准。维数相同也不会串用向量 |
| 浮点 GGUF | 默认用固定的 llama.cpp 量化为 Q8_0，保留原文件。现有量化文件直接用，具体张量及回退见报告 |
| 训练文本变动 | 只补算新文本的向量，重新拟合受影响的任务。拦截词变化仅需重校准。只改验证文本不训练 |
| 兼容的 Qwen2 叙事 GGUF | 检查模板和结构，在隔离目录探测本地工作进程与取消。原版用已固定的工作进程，兼容替换需可选适配器 |
| GameCue GC09 口令头 | 用所选权重回放开发集，通过后输出 C# 和 Godot 数据 |
| GameCue GCG1 微动作参数 | 检查定点数、校验和与采样边界，输出 C# 和 Godot 参数。故事模型的更换不会改变动作训练数据 |
| 格式未知、歧义、工作进程或校验失败 | 报告失败，保留当前配置。需要单独的受信任适配器时，不会偷偷改用网络服务 |

默认不训练基础模型，不运行模型目录中的程序。支持的 GGUF 版本和张量格式有边界。只使用自己审核过来源的本地权重，容器检查无法保证第三方原生加载器一定可处理任意输入。模型、训练数据与第三方库的再分发需另外核对各自条款。

## 使用结果

- `Builds/active.json` 指向最近一次全部成功的候选。`ready.root` 指向可复制目录。未放入的角色通过当前兼容性检查后可以沿用旧配置。一次放入的全部编码器构成新的编码器候选集合，多个候选在 `Candidates` 下分开，不会自动投票或选择最高分的模型。非编码器每类最多一个不同的文件。要从零开始比较，给 `--state` 一个独立的空目录。
- `CSharp` 与 `Godot` 下只包含需要覆盖的部分。合并到完整 SDK 的副本。Godot 编码器目录带 `addons/gamecue_ai`、原生库与 `gamecue` 数据。在 Godot 4.8 将 `res://addons/gamecue_ai/client.gd` 注册为自动加载 `GameCueAI`，导出时保留模型和 JSON。调用方式见[编码器指南](autofit/ENCODER.zh-CN.md)。自定义前缀需要支持该前缀的宿主，普通 Godot 导出会被拦下。`Python` 路径只配套 `Encoder/head.json`。
- `GameCueStory` 目录供受信任宿主使用。将 `storyManifestSha256` 保存在部署目录以外的可信配置里。阅读[工作进程说明](autostory/README.zh-CN.md)。换了模型，需要重新检查回答内容和取消。一次正常启动无法证明它适合剧情。
- 工作缓存、原文件、量化结果和可复制副本需要额外磁盘空间。生成的候选可以直接复制，改坏缓存会被拒绝。不要编辑缓存、活动指针或校验记录。把测试和正式游戏的素材分开，本地报告也不要当作公开数据提交。

## 命令行

在 `Developer` 目录运行。`--plan` 不写缓存、不加载模型。编码器等待量化或显示 `evaluate_dependencies` 时，还需在实际构建中检查配方、工具和训练需求。`--cache-only` 填充缓存并保持当前配置。`--verify` 核对文件完整性、与当前 SDK 的兼容性，并确认 `ready` 指向对应的可复制目录。`--out` 需要一个新的报告路径。

### 更换动作模型时，要不要重训编码器

只放入动作、剧情或口令模型时，现有编码器通过兼容性检查即可沿用。报告中 `retainedRecipeNotChecked: true` 表示本次没有读取项目配方和训练、校准或验证例句。即使文件发生变化，也不会得到新的验证分数。`--verify` 和 `--refresh` 同样不会检查编码器配方。

要应用配方或例句变更，请把**要保留的全部编码器**放回 `Models`，照常构建。可用下面的命令在单独的状态目录尝试[走到院门或原地等待](autofit/ENCODER.zh-CN.md)。需要可信的嵌入模型和配套运行库。只在原始开发包的副本中接入导出结果。

```powershell
python -X utf8 -I -B -S adapt.py --recipe autofit/gate/recipe.json --state GateBuild --plan
python -X utf8 -I -B -S adapt.py --recipe autofit/gate/recipe.json --state GateBuild
python -X utf8 -I -B -S adapt.py --state GateBuild --verify
```

`recipe_requires_encoder` 表示本轮不能使用指定的配方。要应用它，请提交编码器并用普通构建或 `--plan`。只换其他模型、校验或复检时，去掉 `--recipe`。`missing_recipe` 表示需要核对 JSON 文件路径。两种错误都保留当前指针。

### SDK 升级后

在同一份 `--state` 目录运行 `--verify`。使用单独的 SDK 时，用 `--kit` 指定可信的 DevKit 目录。检查 JSON 报告中的 `error` 和 `recovery`。校验或更新失败会保留当前指针和原有交付目录。

| 结果 | 处理方法 |
| --- | --- |
| `stale_reader_check` 或 `stale_motion_check` | 运行 `python -I -X utf8 -B -S adapt.py --refresh`，再执行 `--verify`。工具会核对缓存中的 GC09 或 GCG1 权重，用 .NET 10 SDK 只重跑已过期的检查。 |
| `reader_kit_unavailable` 或 `motion_kit_unavailable` | 恢复完整的 SDK 及配套校验清单，检查 `--kit` 路径。 |
| `stale_encoder_runtime` | 用当前完整开发包执行 `--refresh` 更新 Godot 运行库，无需训练分类器。 |
| `stale_encoder_protocol` | 当前工具无法使用旧分类头。把**要保留的全部编码器**放回模型目录，沿用原配方、配置、精度和线程数，正常构建后复核。兼容的向量和分类器仍可复用。 |
| `stale_story_runtime` | 缓存的剧情工作进程未通过当前离线检查。用当前完整开发包重新提交剧情模型，再执行校验。 |

`--refresh` 只处理当前已选模型，不扫描 `Models`，也不拟合新分类头。成功后可更新当前指针。正常更换部分模型时，同样会检查保留项。复检缓存里的口令头或动作权重时，报告对应条目会标出 `retainedInput: true`。保留旧交付目录及其配套工具，便于回退。

### 命令和配置

```powershell
python -I -X utf8 -B -S adapt.py --plan
python -I -X utf8 -B -S adapt.py --json --out report-01.json
python -I -X utf8 -B -S adapt.py --verify
python -I -X utf8 -B -S adapt.py --precision keep --state TestFloat
```

`Project/profiles.json` 可按原始模型的小写 SHA-256 保存多份编码器选项，仅应用与本次输入完全匹配的条目。只换动作、口令或剧情模型时会跳过这个文件。请核对每个编码器的 `profile`，其中 `project` 表示项目配置，`explicit` 表示命令行指定，`default` 表示使用默认值。新模型未匹配时默认使用空前缀，请先确认模型是否要求特定前缀。读取项目配置时，`unusedProfiles` 会统计本次未用到的条目。需要严格核对文件中的所有条目时，用 `--profiles path.json` 指定配置。只要其中一个键不对应本次提交的编码器，就会以 `unknown_profile` 停止。

可用 `--precision q4` 对浮点输入要求 Q4_K_M。`--threads` 范围 1–8，默认 2。失败时根据 `error` 检查输入、工具和磁盘空间。`--verify` 不能替代游戏验收，建议在目标硬件上记录首次加载、预热后 P95、改口、撤回、错误预览和真实写入各自的结果。
