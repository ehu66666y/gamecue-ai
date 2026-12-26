# 让角色根据语气决定是否做小动作

[English](README.md) · [表演接口](../README.zh-CN.md) · [本地评审](../accent/README.zh-CN.md) · [更换编码器](../../SWAP.zh-CN.md)

一个说话爱抬食指的人，低声道歉时未必会抬手。游戏先决定这句台词是否允许抬手。开发时，编码器把语气描述与两组示例比较，编出一张小表。运行时，本地剧情模型把语气提示和场景、剧情、最近动作、长期习惯一起考虑。抬多高、何时起落由动作层处理。手上拿着道具或玩家打断时，游戏可以随时叫停。

## 编译语气表

从 Developer 目录运行。将 `$state`、`$engine`、`$runtime` 分别指向换模流程已经启用的部署目录、受支持的 Godot 控制台和已核验的原生编码器运行库目录。表里不包含权重。

```powershell
python -ISB -X utf8 performance/delivery/build_table.py --profile performance/delivery/example.json --state $state --engine $engine --runtime $runtime --cache private/voice --out game/delivery.tsv
```

- 默认使用该部署中所有启用的编码器。可多次传 `--only SHA256` 选取成员。也可把 `--state` 换成一组或多组 `--model 文件 SHA256`，直接指定兼容的 GGUF 编码器。仅使用来源与摘要可信的文件。工具不会自行下载权重。
- 把输出的 `sha256` 存入可信的构建配置。游戏只需携带编好的表，保留原始换行。重复构建到同一路径只接受相同字节。改表时请换新文件名。输出目录所在文件系统要支持硬链接。
- 向量缓存留在开发机。模型、运行库、预处理前缀、向量形状和线程数决定能否复用。命中全部缓存时可省略 `--engine` 和 `--runtime`。只改一句描述，每个相关编码器只需计算这句。只调阈值或更换标记名不需要重算向量。换一份模型只重建相应成员。动作头、对话头独立处理。
- `--threads` 每个编码器可选 1 到 16，默认 4。编码器按顺序运行。短描述仍需符合具体模型的上下文长度。若缓存损坏，保留出错记录，换新私有缓存目录重建。

## 在游戏启动时加载

传入经过核验的 Windows 本地工作进程目录、可执行文件摘要、按 ASCII 解码且保留 LF 换行的表，以及构建时单独记录的表摘要。

```csharp
bool started = worker.StartDirected(directory, workerSha256, tableText, tableSha256);
```

```gdscript
var started := worker.start_directed(directory, worker_sha256, table_text, table_sha256)
```

表校验失败会拒绝启动。等工作进程就绪后再提交，保留无模型回退。可用 `BeginCue` 或 `begin_cue` 提名一个已获许可的动作，也可以继续让 `Begin` 自动提名。只剩一个候选时才使用简短评审。多个候选沿用原有流程。外部服务和自定义提供方不接收这个提示。语气未知或标记为 `?` 时，继续使用原来的简短提示。语气表不能授权游戏操作，也不能强制播放姿势。

## 怎么计算

`tones` 可定义 1 到 4,096 个语气。键名区分大小写，长度为 1 到 32，只用 ASCII 字母、数字、点、连字符和下划线。描述最多 160 个字符。描述和参照句都要选编码器能理解的语言。默认参照句为英文，也可用 `anchors` 自定义 `expressive` 和 `restrained` 两组，各 1 到 128 句，两组等长且句子互不重复。`prefixes` 按编码器 SHA-256 指定预处理前缀，只覆盖本表的设置。

每个编码器对两组参照句分别按归一化向量点积排序。比较最接近的一句、前八句（不足八句时用全部）和整组三个范围的平均相似度。取三次差值的平均，再对各编码器等权平均。若差值绝对值不超过 `minimumMilli`（千分单位，0 到 2,000），或同向票数小于 `minimumVotes`，输出 `?`。两个默认值都为 0。需要一致同意时，把票数设为模型数。该分数衡量相似度，不能当成发生概率。建议在未参与制作的新剧情里分别统计多抬手、漏抬手，并安排语气相同、剧情含义相反的对照。

用 `python -ISB -X utf8 performance/delivery/check.py` 检查编译、换模复用和损坏处理。再用 `performance/accent/check.py` 检查两个引擎的解析和本地管道。这两项不运行真实权重，也不评价表演是否自然。
