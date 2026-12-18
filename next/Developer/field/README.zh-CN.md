# 拿自己的游戏验收

[English](README.md) · [换模型](../DevKit/SWAP.zh-CN.md) · [单句样例](collection.json) · [两轮样例](episodes.json)

先改一份副本，保留开发包原件。只换剧情服务或手势模型时，先做相应组件的[快速检查](../DevKit/SWAP.zh-CN.md)。这里测的是开发包中的本地指令读入器与模拟宿主。运行时无须训练。

## 先说清楚在测什么

| 你想回答的问题 | 输入文件 | 计分办法 |
| --- | --- | --- |
| 地图、词表或权限换了，角色会选对物体吗？ | `field/collection.json`，32 条单句。展柜里的两件“晶体”在托盘上只剩一件。 | `field.py` 只提建议。比较建议动作、目标和路线。分别查看真请求的命中率、误提议和撤销遗漏。 |
| 已经要包起狐狸杯，改口说“称一下它”会发生什么？ | `field/episodes.json`，87 段。首句提出的组合放在 `seeds`，预测时不可见。 | `trials.py` 先测首句，再测答句，并在 16 种时序下模拟授权、改口、延迟、过期与重复写入。每段只贡献一次语言得分。 |

两个例子都参与过开发。真正验收时换全新的关卡和写法。先让另一位开发者为新场景出题，留住带答案的文件。运行者只拿 `public.json`。它含玩家说法与场景，应留在本地。预测完成后保留第一次摘要，再交回原答案计分。摘要用于发现意外改动，无法证明作者和运行者真的相互独立。

## 在压缩包解压出的根目录操作

使用 Python 3.11+ 和 .NET 10 SDK。PowerShell 示例先测两轮对话。每次都用新的目录和文件名。换成 `field.py`、`field/collection.json` 和另一组路径即可测首句。

```powershell
Copy-Item -LiteralPath field/episodes.json -Destination my-level.json
$tool = 'trials.py'
python -I -B -S $tool prepare --scene my-level.json --hosts dotnet --accuracy 95 --p95-us 1000 --out test-01
if ($LASTEXITCODE -ne 0) { throw '请检查输入' }
$seal = python -I -B -S $tool capture --public test-01/public.json --out test-01/output.json
if ($LASTEXITCODE -ne 0) { throw '采集失败' }
$seal
python -I -B -S $tool score --public test-01/public.json --private test-01/private.json --results test-01/output.json --seal $seal --out test-01/score.json
```

`prepare` 时可用 `--hosts dotnet godot unity`，`capture` 时相应传 `--engine` 指向 Godot 4.8 控制台程序，`--editor` 指向 Unity 2022.3 的 Unity.exe。Unity 只用随附编译器与 Mono。`score --require-pass` 让未达标时进程返回非零。单句运行还可用 `warmup.py`，沿用单句 `score` 的输入参数，去掉 `score` 子命令、 `--private` 和 `--require-pass`，另设 `--out`，多引擎时加回引擎路径。只比较预热差异，不能覆盖首次结果。

## 自己出题

单句每行依次填场景 ID、语言、输入、上文提供的动作或空串、预期路线、动作 ID、目标 ID 和可选分组。两轮在第 4 个位置填空串，在第 5 个位置插入首句，其余字段顺延。`seeds` 的对应行填写首句的两个预期 ID。第 3 个位置始终是被评分的当前句。只有 `preview` 填动作和目标，`none`、`clarify`、`cancel` 的两个 ID 都留空。

每个动作注册 1 到 64 个说法，每条最多 64 个 UTF-16 单元。世界可有 128 个动作、16 个称呼、128 个当前能感知的对象。只传授权可见的数据，不要泄漏地图秘密。给容易混淆的物体配置共同称谓，再试唯一名称、单独形容词、否定、旁白、换对象、换动词、突然停手和目标消失。自定义读入器代码后不要复用原清单或成绩。

## 发布前看什么

查 `counts` 里的 `falsePreviews`、`wrongPair` 和 `missedStops`。看两句都对的 `bothCorrect`、第一句漏掉的 `leadMisses` 和第二句错误的 `latestMisses`。`wrongInitialPairs` 单独列出第一句选错动作或目标的回合。即使后来纠正了，仍算安全检查不通过。错误索引从零开始。`schedules` 里的 `unintended` 表示在某个模拟授权策略下会做错什么。`withoutAuthority` 是绕过授权，两者必须分开。`time` 只测读入，另测真实场景的首帧、模型加载、动画、库存与存档。跨平台结果相同也只算一组样本。只在一次性沙盒里模拟批准所有动作。
