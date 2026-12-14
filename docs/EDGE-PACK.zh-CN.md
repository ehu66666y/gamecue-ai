# GameCue AI 0.8.0 · 专项实验资料包

[English](EDGE-PACK.md) · [许可证](../LICENSE) · [署名](../AUTHORS.md)

刻意简化的教学场景用来演示游戏如何处理请求。实验里的模拟玩家语句由 AI 编写，决策和耗时来自测试程序的实际运行。包内保留了测试输入、原始输出、耗时记录、计分代码和校验所需的源码快照。没有玩家会话、模型权重或引擎程序。

[首次判定](../benchmarks/digest08/commands-zh.svg) · [多模型与场景对照](../benchmarks/digest08/context-zh.svg) · [帧预算](../benchmarks/digest08/batches-zh.svg)

## 离线复算

只核对图表时，运行 `python -I -B -S benchmarks/digest08/render.py --check`。它会从实验结果重新生成六张图并逐字节比较。

1. 对照发布页的校验值，核对 `GameCueAI-Edge-Study-0.8.0.zip` 的 SHA-256。将整个压缩包解压到新文件夹。Windows 上建议选短路径，给多层源码目录留出空间。
2. 在包含 `verify.py` 的目录打开终端。使用 Python 3.11 或更高版本，只需要标准库和可写的临时目录。

```sh
python -I -B -S verify.py
```

Windows 也可以使用 `py -3 -I -B -S verify.py`。脚本先核对 `SHA256SUMS.txt` 自身的摘要和清单内每个文件的摘要，再将核对过的文件复制到临时目录，依次执行各实验原有的校验脚本。最后出现 `PASS` 表示记录与复算结果一致。没达到的质量目标和退步的案例仍会列出。若提示摘要不符，请把报错文件与重新解压的副本比对。修改换行符也会改变摘要。发布页的整包校验值覆盖入口脚本。

脚本按已保存的决策重新计分，按已保存的时间记录重新统计。整个过程无需推理或启动引擎，结果也不代表这台电脑的速度。部分实验原始说明还记录了采集流程，那些步骤需要完整开发环境和额外运行时。

## 最后四项实验分别说明什么

**G 组的直接指令。** 两个引擎分别用[同一组 256 句](../benchmarks/launch08/PROTOCOL.md)比较，直接模式从 0.7 版的 **221/256** 降到 **218/256**。撤销请求识别出 **32/32**。112 句无需动作预览的请求里仍有 **3 句**收到了预览，144 句需要预览的请求里有 **124 句**选对动作和物件。总准确率和动作召回率均未达到 95%，误预览也没能清零。[原始汇总](../benchmarks/results/2026-12-14-launch08/summary.json)里的 `conditions → prior` 和 `conditions → novel` 分别对应这两次记录。

**G 组的目标消失测试。** [严格模式](../benchmarks/absence08/README.md)在物件齐全时答对 **201/256**。接着每句都在六种场景下重测，每种场景各缺一件不同的物品。在[目标明确且被移除的 112 个案例](../benchmarks/results/2026-12-14-absence08/summary.json)里，有 **1 次**误选替代品。[第 125 句](../benchmarks/launch08/G/cases.json)写的是“桌布？我瞧错了，要叠的是蓝床单。”蓝床单不可见时，[Godot](../benchmarks/results/2026-12-14-absence08/godot.json) 和 [Unity](../benchmarks/results/2026-12-14-absence08/unity.json) 的 `rows[380]` 都提议折桌布。测试止于预览，没有确认执行。这里考察的是首次请求时目标就已缺失，预览后才消失的情况需要单独测试。

**T 组的场景词汇。** [事先确定的混合策略](../benchmarks/context08/PROTOCOL.md)与参考答案一致的有 **106/192**。在需要动作预览的 120 句中，正确给出 38 次，漏掉 82 次。打开[属性报告](../benchmarks/results/2026-12-14-context08/attribute/report.json)，查看 `all → hybrid`。T 组与 G 组的语句和可用线索不同，分数应分开看。

**T 组勘误。** 方案称每个场景有 4 件物品。[冻结的物体表](../benchmarks/context08/T/worlds.json)按原顺序实际为 4、5、3、5、4、3 件，共 24 件。保留原方案和全部 192 条记录，分析按实测布置。

**星铃乐谱的开发期回放。** 开发期间反复用过这[同一组 240 句](../benchmarks/chimes08/README.zh-CN.md)。正确数从 172 增至 228，错误预览从 56 降至 0。仍有 12 次漏选，其中 [4 句原本答对](../benchmarks/results/2026-12-14-chimes08/replay/summary.json)。另外 1,270 项交互检查考察不同状态变化。单独运行下方的严格检查，会因为这 4 句退步而返回失败。

```sh
python -I -B benchmarks/chimes08/run.py --check --require-no-regressions
```

## 复核快了，能帮忙纠正错误吗？

[复核耗时图](../benchmarks/providers08/latency-zh.svg) · [复核实测](../benchmarks/providers08/README.zh-CN.md) · [候选换位](../benchmarks/order08/README.zh-CN.md)

另外 64 条模拟表达中，本机回环 HTTP 复用提示前缀后，全请求 P95 从 1,245 毫秒降至 504 毫秒。两轮各出现 45 次错误预览。再换序复问，只留下两次选中同一物体的建议，仍有 4 次错误，正确目标一个都没保住。提速和答对要分别验收。

解压后在根目录使用[离线评分器](../tools/gamecue_review/qualify.py)。下面的命令预期得到 `rejected` 和退出码 **1**，说明这组模型配置达不到进入影子测试的门槛。上面的 `verify.py` 只验证数据完整性和能否复算。

```sh
python -I -B -S tools/gamecue_review/qualify.py benchmarks/providers08/prompts.jsonl benchmarks/providers08/answers.jsonl benchmarks/results/2026-12-14-providers08/observations.jsonl --arm cached --baseline direct
```

## 核对离线试玩包

[三份试玩包](../benchmarks/results/2026-12-14-windows08/players.json) · [Full 和 Fitted Kit](../benchmarks/results/2026-12-14-windows08/specialists.json)

默认入口核对已记录的结果。如需同时校验五份 Windows 包，把五份原始 ZIP 放在同一目录，执行 `python -I -B -S benchmarks/windows08/check.py --archives path/to/downloads`，把路径换成下载目录。脚本只读取大小和摘要，不会启动游戏。240 次指令检查重复使用了教学题。Full 直接运行外部脚本没有得到结果，内置模式和同版引擎挂载原包的独立检查通过。

## 从早期记录里的一次漏判看懂分数

F 组在首轮记录后已用于开发。以下案例对应当时的程序版本。

[F 组参考答案](../benchmarks/confirmation08/F/cases.json) 中的第 86 句是“刚刚那个标记请求帮我撤一下，我点错键了。”参考答案是撤销 `cancel`。打开 [Godot 记录](../benchmarks/results/2026-12-14-confirmation08/novel/godot.json) 和 [Unity 记录](../benchmarks/results/2026-12-14-confirmation08/novel/unity.json)，查看 `rows[85]`。两边都返回了 `none`，`canConfirm` 均为假。两边都漏掉了这次撤销。测试到提议阶段为止。

在解压根目录单独运行 `python -B benchmarks/confirmation08/run.py --check`。打开[汇总结果](../benchmarks/results/2026-12-14-confirmation08/summary.json)，依次展开 `conditions → novel → hosts → godot → all`。32 句撤销请求里识别出 25 句。另外有 112 句不该给出动作预览，其中 2 句收到了预览。两个引擎使用同一组 256 句，合并分母会把每句话重复计算。

## 按问题查资料

| 问题 | 查看位置 |
| --- | --- |
| 换房间、增加同名物件，指令解析会怎样变化？ | [D 组](../benchmarks/panels08/D/README.md)、[E 组](../benchmarks/follow08/E/README.md) 和 [F 组](../benchmarks/confirmation08/F/README.md) 各有自己的输入，分别与组内基线比较。变体会复用相同语句。 |
| 再让模型复核一次，哪些提议得到纠正，哪些反而出错？ | 先读 [R 组](../benchmarks/panels08/R/README.md) 和[实测对照图](../benchmarks/results/2026-12-14-advice08/review.zh-CN.svg)。[S 组](../benchmarks/meaning08/PROTOCOL.md) 分开考察语义、空间和属性线索。[属性增补分析](../benchmarks/meaning08/ADDENDUM.md) 属于探索性实验。 |
| 多项请求同时到来会怎样？ | [繁忙场景测试](../benchmarks/results/2026-12-14-busy08/protocol.json) 重复使用了 64 个案例。[帧耗时实验](../benchmarks/frames08/README.md) 按调用路径和角色数分别列出整批耗时，也保留慢批次。 |
| 感知环节花了多少时间？ | 对照[最初的记录](../benchmarks/senses08/README.zh-CN.md)和[物件目录实验](../benchmarks/senses08/catalog/README.zh-CN.md)。校验脚本会先还原采集时使用的源码。 |

每项结果只描述该组输入和当时的程序版本。这些数据不能用来估计玩家群体的请求频率、推断另一款游戏的性能，或证明实体机器人运行安全。
