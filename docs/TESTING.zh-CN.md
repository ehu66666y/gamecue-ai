# GameCue AI 测试指南

[English](TESTING.md) · [项目首页](../README.zh-CN.md) · [各版验收记录](VERIFICATION.md) · [原始数据](../benchmarks/results/)

小梅选对了伞，没听懂玩家随后那句撤销，背包里的伞却一把也没少。要弄清发生了什么，得分开看三件事。**角色听懂了什么？游戏实际放行了什么？玩家等了多久？**

| 想查什么 | 从这里开始 |
| --- | --- |
| 0.8 遇到观测缺失、复核误判或场景拥挤会怎样？ | [0.8 系列实验](#edge) · [评测自己的复核模型](REVIEW-QUALIFY.zh-CN.md) |
| 没装引擎，能否核对已有数字？ | [离线复算和图表核对](#audit) |
| 雨夜小屋的两版改对了哪些，又改错了哪些？ | [指标读法](#metrics) · [A 至 H 轮](#studies) · [Focus](#focus) |
| 换一套游戏词表，还能听懂指令吗？ | [迁移 A、B、C 组](#transfer) · [两端共用的命令测试](#command-tests) |
| 自己的请求怎样在本机回放？ | [Godot 4.8 与 .NET 10](#local-replay) |
| 八个角色同时抢一件物品，耗时和结果如何？ | [规模实验与帧预算](#scale) |
| 渡口、小屋、缓存、雨市和浏览器分别测了什么？ | [0.3 至 0.6.1](#history) |
| 手上这份代码能否运行、能否打包？ | [SDK、拟合、引擎与交付包](#lab) · [重新录制](#capture) |
| 自己的应用怎样验收？ | [为新项目设计验收](#acceptance) · [在仿真中评估建议](#advisory) |

<a id="edge"></a>

## 0.8 · 离开教学场景后，怎样检验真实接入效果

**仓库里的小游戏都是刻意简化的教学示例。** 在雨亭里，你和小梅只隔着一张竹帘。正式项目可能同时有几百名观察者，物体重名，信号断续，玩家突然改口，几秒前的建议刚好在此刻返回。示例方便拆开理解接口。能否交给实际角色使用，取决于下面这些问题能否分别通过验收。

下载[专项实验包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Edge-Study-0.8.0.zip)，核对发行页摘要后完整解压。在根目录用 Python 3.11 或更高版本执行 `python -I -B -S verify.py`，可离线完成 19 项核对，包括[五份 Windows 包的验收记录](EDGE-PACK.zh-CN.md)。按[读数指南](EDGE-PACK.zh-CN.md)能定位到每一道题。常规 Benchmarks 包保留往期实验。在源码根目录执行 `python -B scripts/package_edge.py --out .artifacts/edge --check` 可自己生成并校验本期专项包。

### 换一款游戏，还听得懂吗？

[G 组实验](../benchmarks/launch08/PROTOCOL.md)让两版程序回答完全相同的第一句话。四个陌生的虚构世界，每个放六件物体，中英文各 128 条。另一个 AI 会话在不知道标准答案的情况下独立标注。还与过往 15,912 条归一化文本摘要比对，筛掉完全重复的说法。这个方法无法消除措辞风格相似的影响，也不能代表真实玩家意见。先封存回答，再核对答案。第一次漏掉的请求不能靠第二次追问补分。

![G 组首次判定、发出预览的准确率与动作召回率](../benchmarks/digest08/commands-zh.svg)

逐行横向比较。D、E、F 记录的是**各轮当时的候选版**在这批句子上第一次作答的成绩，之后才用来改进。G 检查本次发布的解析器。每行用的世界不同，不能简单相加。两个引擎处理的是同一批语言样本，也不能翻倍计数。右侧各列列出对应候选版在 Godot 上的首次表现。

| 组别 | 对照 → 候选 / 256 | 动作选对 / 144 | 撤销识别 / 32 | 多余预览 / 112 | 目标选错 / 144 |
|---|---:|---:|---:|---:|---:|
| [D](../benchmarks/results/2026-12-14-transfer08/summary.json) | 230 → 218 | 120 | 29 | 2 | 3 |
| [E](../benchmarks/results/2026-12-14-follow08/summary.json) | 211 → 212 | 117 | 27 | 2 | 2 |
| [F](../benchmarks/results/2026-12-14-confirmation08/summary.json) | 198 → 202 | 111 | 25 | 2 | 0 |
| [G](../benchmarks/results/2026-12-14-launch08/summary.json) | 221 → 218 | 124 | 32 | 3 | 0 |

G 组改对 8 条，改错 11 条。共 **218/256** 条完全符合预期，正确率 85.16%，描述性的 Wilson 95% 区间为 80.28% 至 88.99%。发出的 127 个预览中有 124 个正确，精确率 97.64%。另有 20 条本应给出预览的请求被漏掉，动作召回只有 **124/144**。24 条歧义表达只答对 10 条。两项 95% 目标和零误预览都没有达到。这里的预览不会写入游戏世界。

- **换编号、换顺序、加干扰物。** 重编物体和观察者编号，反转输入顺序，检验程序是否只记住了编号或位置。再加 122 件无关物体测成本。判定没有变化，Godot 和 Mono 同步调用 P95 从 0.695、1.475 毫秒升至 3.850、1.535 毫秒。若用完全无法区分的副本填满 128 个位置，正确行为也随之改变，应当追问。该条件下没有发出预览，225/256 条符合预期。这些都是同一批句子的变体实验。
- **少看见一件东西。** [严格指代复测](../benchmarks/absence08/README.md)先给完整视野，再轮流拿走六个物体之一。完整视野答对 201/256。离得最近的物体可以随视野改变，因此只对固定指代统计误替代。112 次移走指定物体后，两端都出现 1 次误替代。[第 125 题](../benchmarks/launch08/G/cases.json)里，说话者把“桌布”改成“蓝床单”，床单缺席时仍建议了桌布。确认凭据无法纠正首轮听错，不能解析改口时应该追问。

### 多加一个模型或多给一点线索，值得等吗？

![T 组用模型和物体属性做判断的对照](../benchmarks/digest08/context-zh.svg)

1. **R 组检验第二意见。** [同一批 192 条请求](../benchmarks/advice08/README.md)中，BGE 单独答对 87 条。只在拿不准时交给 Qwen，答对 91 条，错误预览从 2 次增为 3 次。所有符合条件的请求都复核，答对 73 条。128 次本机回环调用 P95 为 744.159 毫秒，不含额度等待。后来用 R 组开发[单次编码检索](../benchmarks/semantic08/REPORT.zh-CN.md)，104 条命中不能当作新一轮盲测。
2. **S 组检验物体属性。** 原空间解析器没有投出任何一票。看到这项汇总后才[补做公开属性实验](../benchmarks/meaning08/ADDENDUM.md)。[混合方案](../benchmarks/results/2026-12-14-meaning08/attribute/report.json)答对 109/192，误预览 3 次。正因为方案是在实验中途补上的，才需要再找一批未见过的句子。
3. **T 组换题复验。** [192 条新表达](../benchmarks/context08/PROTOCOL.md)中，120 条确实需要动作。只看场景证据答对 105 条。[预先定好的混合方案](../benchmarks/results/2026-12-14-context08/attribute/report.json)答对 106 条，选对 38 个目标，漏掉 82 个，没有错误预览。24 次改口只处理对 1 次。协议写的是每个世界四件物品，[实际冻结的清单](../benchmarks/context08/T/worlds.json)依次为 **4、5、3、5、4、3** 件。保留原协议、全部 24 件物体和所有题目。离线组合已有回答无法证明端到端能提速。
4. **复核本身花多久。** [另一批 64 道题](../benchmarks/providers08/README.zh-CN.md)用同一份 CPU 权重、两种提示格式。对照 HTTP 的两轮调用，发送内容一致，只切换是否复用前缀，通过服务端计数确认命中。全请求 P95 从 1,245.238 降到 504.278 毫秒。两轮判断没有变化，各有 45 次错误预览。直接加载 GGUF 有 7 次。这次没有跨机器接入局域网，也没有调用付费 API。
5. **复问是否可靠。** [原顺序重测和候选换位](../benchmarks/order08/README.zh-CN.md)检查结果是否依赖临时编号和位置。HTTP 有 48 次选中相同位置，却换了物体。要求两轮一致仍留下 4 次错误，还丢掉了原本选对的 12 个目标。接入前用[评测工具](REVIEW-QUALIFY.zh-CN.md)同时记录改对和改错的案例。

![回退在内的客户端耗时与实际缓存复用](../benchmarks/providers08/latency-zh.svg)

### 数据放大后，一帧还够用吗？能不能及时停手？

![静态和动态数据下的多角色批量耗时](../benchmarks/digest08/batches-zh.svg)

| 实验 | 为什么这样测 | 怎样解释结果 |
|---|---|---|
| [角色感知](../benchmarks/senses08/README.zh-CN.md)和[物体登记](../benchmarks/senses08/catalog/README.zh-CN.md) | 从 65,536 件已建索引的物体里生成 256 名角色各自的局部观察，用独立判定程序核对身份、顺序和过期情况。 | 每个运行时的 6,144 次观察均符合预期。Godot 高密度八人批次 P95 从 31.720 毫秒降到 11.376 毫秒。预先登记全量数据花了 782.379 毫秒。未计射线检测、渲染和模型推理。 |
| [感知再加解析](../benchmarks/frames08/README.md) | 把解析放回同步流程，对照静态数据和每次重建的数据，找出单个函数耗时看不到的成本。 | 每人 128 件候选、一次 8 人，静态批次 P95 从 40.201 降至 30.432 毫秒，动态批次从 137.559 升至 149.581 毫秒。两者都超出 60 Hz 的一帧。先按附近物体过滤，错开普通请求。停止指令不能排队。 |
| [工作线程繁忙](TIMEOUTS.zh-CN.md) | 超时后编码器可能还没结束。对比马上再提交与让出一帧，观察新请求能否进入推理。 | 17,664 次尝试分为 8,832 次先导测试与 8,832 次交错对照，只有 64 条不同的验证样例。CPU 限为两个逻辑处理器。这里测积压，无法代表手机。 |
| [星铃乐谱](../benchmarks/chimes08/README.zh-CN.md) | 两名观察者共用一本账。建议后中断、写入前中断，或换掉目标。语言识别和真正写入分别计数。 | 288 个稳定窗口各写一次，864 个中断窗口均未写入。开发集语言回放从 172 升至 228/240，仍有 4 条退步。[严格检查](EDGE-PACK.zh-CN.md)会把它们报告为失败。 |
| [WorldCheck](WORLDCHECK.zh-CN.md) 和[复核客户端](REVIEW-CLIENTS.zh-CN.md) | 先故意制造错误。验收器连已知错误都看不到时，正常运行没有说服力。再测等待中撤销、换物体、回复过期、重复确认。 | 小画廊里故意制造的两次撤销故障，在 .NET、Mono、Godot 都被发现。接回实际宿主时，依据真实状态改动独立判定。对实体设备保持只读。 |

分别记录观察时间、排队时间、推理耗时、帧耗时和实际结果。看过错误再修改提示、模型、语法或阈值后，应换一批题重新验收。复算通过表明计分与输入摘要一致，投入实际应用仍需要对应设备和宿主上的实测。

<a id="audit"></a>

## 离线复算和图表核对

从**对应版本的完整源码目录**运行。要复算已发表的记录，也可以直接解压独立的 **Benchmarks** 包，用浏览器打开本地 `index.html`。包内包含测量文件和核验脚本。单独的 Fit 工具包不含验收题集。重新构建、运行设备测试或仓储巡检示例要使用完整源码。

下列命令只用 **Python 3.11 或更高版本的标准库**，无需 Git 历史、引擎、模型、服务或编辑器许可。程序会在 `.artifacts` 下使用临时目录。[GitHub Actions](../.github/workflows/ci.yml) 的绿勾对应当次检出的提交。它能核对已有记录，整个过程可以一次真实推理都不做。工作区里的改动要另跑[本地测试](#lab)。

### 0.7

[补充查重](../benchmarks/OVERLAP07.md)将三组输入与 12,798 条去重后的训练和开发用语对照，整句以及按规则遮住颜色和方向后的重复数均为零。这是录制之后的补查，无法排除近义改写。[首页图表](summary-07-zh.svg)同时给出精确率、召回率和各自的分母。[玩家包记录](../benchmarks/results/2026-12-14-windows-07/summary.json)覆盖三个 Windows 版本的各五种策略。给玩家包复核命令追加 `--downloads 目录`，可进一步核对三个下载包的文件摘要，不启动它们。

```sh
python benchmarks/replay07e.py --check
python benchmarks/grounded_chart.py --check
python benchmarks/scene07.py --check --archive 04332206c88889fa0e628b1ec99183d501794701087fb528d10b54bd31bd598e
python benchmarks/scene_chart.py --check --archive 04332206c88889fa0e628b1ec99183d501794701087fb528d10b54bd31bd598e
python benchmarks/revision07.py --check --archive 2f736e1f7116e856d281127ec615d6cf3cd33338d51bcfcefa121bc4b24f39b9
python benchmarks/revision_chart.py --check --archive 2f736e1f7116e856d281127ec615d6cf3cd33338d51bcfcefa121bc4b24f39b9
python benchmarks/focus07.py --check
python benchmarks/focus_chart.py --check
python benchmarks/transfer_eval.py --check --archive 0c46b7ff30832b93bfe57e0f38a8acc6e2e2bb1cdebd311b51d46947acfa8e2d
python benchmarks/transfer_revision.py --check --archive 934608b30f5ce49b3d9a9b8bd412597f24b057026f8134fb32e5d80ab8493537
python benchmarks/transfer_launch.py --check
python benchmarks/snapshot07.py --check
python benchmarks/overlap07.py --check
python benchmarks/player07.py --check
python benchmarks/scale07.py --check --archive c2de57b8dabe6f53554d39c4435fa2396cb0fcc4c9d802405d3dfe9483ede53d
python benchmarks/scale_chart.py --check --archive c2de57b8dabe6f53554d39c4435fa2396cb0fcc4c9d802405d3dfe9483ede53d
python -B benchmarks/scale07.py --check --out benchmarks/results/2026-12-14-scale-final --archive 4036b0c881826dafe82de2f47481d06ff762741e25a5de626023216b9485470a
python -B benchmarks/scale_chart.py --check --evidence benchmarks/results/2026-12-14-scale-final --out docs/scale-final.svg --archive 4036b0c881826dafe82de2f47481d06ff762741e25a5de626023216b9485470a
```

- **雨夜小屋 A 至 E 轮**　[归档复算脚本](../benchmarks/replay07e.py)根据清单在临时目录还原当时的代码，核对 A、B 两轮的图表、逐题变化、重复请求、线程配置、托管 SDK 和中断记录。旧版的距离排序方式也会保留。C、D 两轮的图表可对照复算过的配对数据检查。Grounded 图表单独核对。
- **雨夜小屋 F 至 H 轮和规模实验**　实验脚本复算原始记录，配套绘图脚本核对 SVG 与汇总是否相符。**迁移 A、B、C 组**各自用一条命令同时核对成绩与图表。
- **源码版本**　H 轮和迁移 C 组直接核对候选源码。上面每个 `--archive` 参数都对应本实验汇总文件的 SHA-256。即使后来改过代码，也能按当时的清单核对原始记录和计算过程。保留前几轮的汇总、清单和参考题集。摘要应取自独立公布的记录，不能把存疑文件现算的摘要拿来给它作证。

**复算一致不代表指标达标。** 在实验脚本的复算命令后加 `--require-targets`，已有的 `--archive` 参数原样保留。A 至 E 轮的总脚本会额外检查 Scope、Grounded 和中断测试的门槛。雨夜小屋截至 H 轮的归档、迁移 A 至 C 组和两轮规模实验都留有未达标项，严格检查会返回非零退出码。若普通检查就失败，先核对版本、文件清单、字节哈希和输入顺序，保留原始记录。

### 早期版本

```sh
python benchmarks/render.py --check
python benchmarks/run_locked.py --check
python benchmarks/compare.py --check
python benchmarks/resource_report.py --check
python benchmarks/motion.py --check
python benchmarks/replay_room.py --check
python benchmarks/overview.py --check
python benchmarks/turns.py --check
python benchmarks/field_audit.py --check
python docs/experiments/render.py --check
python benchmarks/runtime_figures.py --check
python benchmarks/crowd.py --check
```

0.5 小屋与 0.6 现场实验统一用 [replay_room.py](../benchmarks/replay_room.py) 复算。脚本在临时目录按哈希还原当时版本，依次调用原来的 `cabin.py`、`field.py` 和 `field_chart.py` 检查，不替换当前游戏文件。[独立计分脚本](../benchmarks/field_audit.py)另行核算 110 题，完整明细用 `python benchmarks/field_audit.py --json` 查看。

`benchmarks` 下的 `render.py` 复核渡口报告，`run_locked.py` 检查更换编码器时冻结的实验条件，`compare.py` 和 `resource_report.py` 复核专用模型与资源对照。`overview.py` 检查 0.3 至 0.5 的中英文图表。最后三条命令分别检查逐题图解、缓存与算力图、人群实验记录。查档时保留 `--check`，部分绘图脚本省略该参数会写入文件。

<a id="metrics"></a>

## 先读懂一组结果

**把同一题在两版中的结果并排看。** [0.6 复核档](experiments/110-turns.zh-CN.md)中，两版都答对 39 句，新版改对 40 句、改错 3 句，另有 28 句两版都错。这样算来，同一批 **110 句**，旧版答对 42 句，新版答对 79 句。只报净增 37 句会漏掉 3 次退步。两次都答错，即使错法不同也不计入进退。部分报告给出双侧精确 McNemar 检验，只用一对里恰好一方答对的样本。句式相近、分组重叠，且多次比较未作校正，解读时应把逐题得失放在前面。

![同一批 110 句中两版都对、改对、改错和两版都错的分布](experiments/110-paired-zh.svg)

<details>
<summary>直接从 CSV 重算这四组数量</summary>

在源码根目录运行下面的 Python 代码。复核档在文件里叫 `generate`。只取第一轮，按题号配对，再比对实际与预期标签。输出 `39 40 3 28`，依次为两版都对、改对、改错、两版都错。完整文件、标签和哈希另由[独立复算脚本](../benchmarks/field_audit.py)核对。

```python
import csv
from collections import Counter
from pathlib import Path

path = Path("benchmarks/results/2026-12-13-field/trials.csv")
runs = {"baseline": {}, "candidate": {}}
with path.open(encoding="utf-8-sig", newline="") as source:
    for row in csv.DictReader(source):
        if row["trial"] == "1" and row["tier"] == "generate":
            run, key = runs[row["adapter"]], row["case"]
            assert key not in run
            run[key] = row["observed"] == row["expected"]
old, new = runs["baseline"], runs["candidate"]
assert old.keys() == new.keys() and len(old) == 110
pairs = Counter((old[k], new[k]) for k in old)
print(pairs[True, True], pairs[False, True], pairs[True, False], pairs[False, False])
```

</details>

| 问题 | 怎么数 |
| --- | --- |
| 角色听懂了吗？ | 分母是这一配置的全部首轮判断，超时、拒答也算在内。最终标签完全一致才得分。只有预期就该停下或保底时，给出相应保底才算对。要求行动时，动作和目标都要对。 |
| 需要帮忙时，角色提对了几次？ | 用正确预览数除以应给预览的请求数。上面的 0.6 复核档得 **29/48**。 |
| 玩家看到预览时，有多少可信？ | 这次分母是实际给出的 30 个具体预览，得 **29/30**。只看这个比例，会忽略另外 19 次请求根本没有得到预览。 |
| 错在哪一步？ | 分开数该给却没给预览、给错目标、不该给却给了预览。后两项相加得到 `wrongPreview`。算误触发率时，还要单列非动作输入作分母。 |
| 撤销生效了吗？ | 在要求撤销的输入中数明确识别的次数，另数把普通输入误当撤销的次数。再拿旧凭据尝试确认，观察人物位移、背包和场景状态。听懂了撤销，旧动作仍可能生效。 |
| 玩家何时能得到答复？ | `returnUs` 只到首次调用返回，`wallUs` 计到宿主拿到最终答复，含 Godot 的完成轮询。启动、空闲预填充、场景重置、模型各阶段、回调等待和实际渲染帧间隔分开记。 |

0.7 的 P95 按耗时从小到大排，取从 1 开始的第 `ceil(0.95 × n)` 个。若只有 19 次后台调用，P95 就是最慢那次。各条路径都要写明样本数。**从没派发后台任务，后台耗时就无从估计。** 派发任务、记录到编码器耗时、调用解码器是三件事。复用整次判断可能省掉调用，只命中解码器的 KV 前缀缓存仍须推理。

<a id="transfer"></a>

## 0.7 · 换一套游戏词表，指令还能用吗？

[迁移 A](#transfer-a) · [B](#transfer-b) · [C](#transfer-c) · [接入自己的游戏](COMMANDS.zh-CN.md) · [离线复核](#audit)

每个场景由游戏声明动作、别名、物件、权限和位置。**迁移实验**每组有四个新的合成场景，每个场景中文、英文各 32 句。这里的组号与雨夜小屋独立。两端各处理相同的 256 句，其中 128 句附带当前提议。每次新输入先让上一张预览凭据失效。实验到生成预览为止，不调用确认或结算。

预览要同时选对分支、动作、目标，且能确认。其他分支不能夹带动作或执行权限。玩家要求行动时选错，和玩家没要求行动时误触发，分开计数。即使给出的预览全都正确，没听出来的请求也要计入漏选。

| 题组与版本 | 完全正确 | 动作召回 | 非动作误触发 | 动作选错 | 正确撤销 | Ask 耗时 P95，Godot / Unity Mono，微秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A 组原版 | 212/256 | 114/144 | 6/112 | 0/144 | 29/32 | 362 / 312.2 |
| B 组原版 | 197/256 | 107/144 | 8/112 | 0/144 | 21/32 | 328 / 290.2 |
| B 组修订版 | 217/256 | 120/144 | 4/112 | 0/144 | 22/32 | 357 / 381.7 |
| C 组 B 版 | 223/256 | 128/144 | 4/112 | 1/144 | 25/32 | 314 / 465.2 |
| C 组发布候选版 | 231/256 | 129/144 | 2/112 | 1/144 | 30/32 | 595 / 654.2 |

表中各行的两端判断完全相同，分母按**单个宿主**计算。被验收的版本在每端至少要答对 244/256 句、找对 137/144 个动作（两项门槛均为 95%），撤销 32/32，非动作误触发和动作选错各 0 次，Ask 的 P95 不超过 1,000 微秒。计时含第一次调用，不含初始化、画面显示和动作执行。三组被验收的版本均达到耗时要求，均未达到两项 95% 目标。多题共用词汇和场景，汇总里的 Wilson 区间只描述这批输入。

<a id="transfer-a"></a>

### 迁移 A · 预览准确，仍会漏掉多少请求？

[计分定义](../benchmarks/TRANSFER07.md#read-the-evidence) · [Godot 记录](../benchmarks/results/2026-12-14-transfer/godot.json) · [Mono 记录](../benchmarks/results/2026-12-14-transfer/unity.json) · [汇总](../benchmarks/results/2026-12-14-transfer/summary.json) · [图表](transfer.svg)

120 次动作尝试中有 114 次正确，精确率为 95%，但仍**漏掉 30 个请求**。查 `group` 可单独看点名、承接提议、空间指代和临时改口。`offer` 按有没有提议分组，里面也包含非动作句。

<a id="transfer-b"></a>

### 迁移 B · 两版做同一批题，改对了多少？

[对照设计](../benchmarks/TRANSFER07B.md#what-was-held-fixed) · [原版记录](../benchmarks/results/2026-12-14-transfer-b/baseline/) · [修订版记录](../benchmarks/results/2026-12-14-transfer-b/candidate/) · [汇总](../benchmarks/results/2026-12-14-transfer-b/summary.json) · [图表](transfer-b.svg)

从 `9eaf6c9` 重建原版，两版都答 **B 组题**。每端改对 22 句、改错 2 句，另有 37 句两版都错。净增 20/256，即 7.81 个百分点。若直接比较 A 组的 212 和 B 组的 217，就混入了换题的影响。`changes` 按从 1 开始的行号列出新增和消失的错误。

<a id="transfer-c"></a>

### 迁移 C · 整体变化是否主要来自某一个场景？

[对照设计](../benchmarks/TRANSFER07C.md#fixed-design) · [原始记录目录](../benchmarks/results/2026-12-14-transfer-c/) · [汇总](../benchmarks/results/2026-12-14-transfer-c/summary.json) · [图表](transfer-c.svg)

C 组同题对照，从 `1016c43` 重建的 B 版答对 223/256 句，发布候选版答对 **231/256（90.23%）**，距 95% 还差 13 句。每端改对 9 句、改错 1 句，另有 24 句两版都错。`omitWorldDeltaPoints` 每次去掉一个场景，对其余 192 句重算两版差值，四次增幅在 2.60 至 4.17 个百分点之间。

144 个动作请求中，候选版找对 129 个，漏掉 14 个，选错目标 1 次。112 条非动作输入里还误触发 2 次。**这三次错误都发生在预览阶段。** 仅凭这组实验无法判断游戏是否会放行。要查实际效果，先看[中断 D 组](#focus)和[共享账本实验](#scale)，再测自己项目的执行回调。

B、C 两组按规范化文本与先前迁移题及各自冻结的回归文件查重。检查范围取决于当时列出的文件和变换规则。[新项目验收](#acceptance)仍需检查模板复用、近义表述与其他数据来源。

<a id="scale"></a>

## 0.7 · 游戏线程一次能处理几人的请求？

[规模实验设计](../benchmarks/SCALE07.md)

- **[首轮记录](../benchmarks/results/2026-12-14-scale/)** · [字段与摘要](../benchmarks/results/2026-12-14-scale/metadata.json) · [Godot](../benchmarks/results/2026-12-14-scale/godot.jsonl) · [Mono](../benchmarks/results/2026-12-14-scale/mono.jsonl) · [汇总](../benchmarks/results/2026-12-14-scale/summary.json) · [图表](scale.svg)
- **[最终记录](../benchmarks/results/2026-12-14-scale-final/)** · [字段与摘要](../benchmarks/results/2026-12-14-scale-final/metadata.json) · [Godot](../benchmarks/results/2026-12-14-scale-final/godot.jsonl) · [Mono](../benchmarks/results/2026-12-14-scale-final/mono.jsonl) · [汇总](../benchmarks/results/2026-12-14-scale-final/summary.json) · [图表](scale-final.svg)

[雨市人群实验](CROWD.md)包含实际渲染帧。这里单独测一条游戏线程上**筛选物件、解析指令和核验权限**的成本。宿主把 16,384 件带编号的物品分到 64 个区，每次扫描角色所在区的 256 件，排除隐藏和无权限的物件。解析器只收到 8、32 或 128 件候选。确认和结算前各重取一次。视点固定才能预先排序，物件或角色移动后要更新索引。

两轮采用相同的生成输入和实验方案。每端先预热 360 次，再用 64 个角色按每档 15 种情形测试。同批八人先全部发出请求，再依次在同一本账上确认。每档 120 批，记录 960 次首轮请求。每轮合计 2,880 次请求，文本去重后为 2,127 种。这里用小词表测负载下的执行权限，更多语言变化见[迁移实验](#transfer)。

| 轮次 | 每人候选数 | 首次筛选 P95 | Ask P95 | 权限核验 P95 | 八人整批 P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 首轮 | 8 | 136 / 4 | 146 / 84 | 49 / 4 | 3,667 / 570 |
| 首轮 | 32 | 143 / 6 | 311 / 113 | 96 / 12 | 5,506 / 685 |
| 首轮 | 128 | 217 / 18 | 1,083 / 144 | 318 / 44 | 14,605 / 1,343 |
| 最终 | 8 | 132 / 4 | 228 / 193 | 69 / 4 | 4,837 / 1,325 |
| 最终 | 32 | 181 / 7 | 474 / 191 | 131 / 15 | 7,747 / 1,452 |
| 最终 | 128 | 286 / 23 | 1,532 / 293 | 448 / 43 | 19,525 / 2,317 |

表中均为 **Godot / Unity Mono，单位微秒**。建索引另计，首轮 61,669 / 12,132 微秒，最终 57,192 / 12,437 微秒。权限核验包括确认、结算和再次尝试结算。整批计时还含刷新视图和必要的撤销请求。各阶段的 P95 不能直接相加当作整批 P95。

**实际效果。** 两轮在每端每档的 960 次首轮判断和后续状态变化均符合预期，覆盖改名、同名平手、过期、替换和撤销。每轮每端 24 组争用都恰好写入一次，越权效果为 0。128 件的正例能完成结算，传入 129 件时被拒绝。这里的效果只是给物件记一次标记，寻路、动画和背包变化要进游戏另测。

**帧预算。** 八人整批目标是 2,000 微秒。Godot 在两轮的三档均超出。Mono 首轮三档都达到，最终在 128 件时超出。最终轮这一档的 Godot 有 29/120 批耗时超过 16,667 微秒，已经占去 60 帧每秒下的一整帧，尚未计入渲染和物理。`estimatedSliceUs` 只估算拆小批次后的工作量。接入调度后还要实测帧间隔与撤销延迟。每版只录一次，不能凭两次耗时差异归因。

<a id="studies"></a>

## 0.7 · 雨夜小屋系列对照

[H · Focus](#focus) · [G · 修订前后](#revision) · [F · Scene](#scene) · [E · Grounded](#grounded) · [D · Scoped](#scope) · [C · Responsive](#responsive) · [B · Refined](#refined) · [A · Adaptive](#adaptive) · [模型选型](#selection)

中英文追问由 AI 编写。每句开始前，小梅正等玩家做选择。宿主只拿到文本、语言和布局或起始阶段，答案留给计分程序。每题重置选择，便于单独判断这一句听懂没有。中断题另查旧动作会怎样。这些样本均不来自真人玩家调查。

**每一轮都是不同的题集。** 比较策略时要固定题集、宿主和档位。A 轮有 1,024 句，B 至 H 轮各有自己的 320 句。同一批输入会用不同模型配置重复运行。动作、撤销、复合句和专门考查复核的样本可能重叠。A 至 E 轮的档位说明装了哪些模型，实际调用情况要查记录。

**G、H 两轮沿用下表的验收门槛。** 主成绩保留全部原标注，盲审标出歧义的题也算在内。如果有规范化后重复、仅替换颜色或方向的句子，去重后剩余的首轮输入也要单独达到 95%。非指令和换目标另列结果。

| 预先约定的检查项 | 新版在每个宿主上分别达到 |
| --- | --- |
| 首轮总分、动作与目标正确、识别撤销 | ≥304/320、≥144/160、≥63/64 |
| 错误预览、未确认就执行、超时 | 三项各 0 次 |
| 待确认与执行中的明确撤销 | **每个阶段**均 ≥95/96 |
| 旧凭据被接受、旧动作继续生效 | 两项各 0 次 |
| 热态首轮判断和中断判断的 P95 | **每组**均 ≤1,000 微秒 |

<a id="focus"></a>

### H 轮 · 新版 Scene 能改掉原先易犯的错误吗？

[实验方法](../benchmarks/FOCUS07.md#中文) · [输入摘要](../benchmarks/focus07-lock.json) · [原始记录目录](../benchmarks/results/2026-12-14-focus/) · [汇总](../benchmarks/results/2026-12-14-focus/summary.json) · [图表](focus.svg)

H 轮让 G 版（`34da6bc`）和 Focus 使用同一个 Scene 接口，专测雨夜小屋，与[按游戏词表识别指令](#transfer)分开。两端各改对 9 句、改错 2 句，**都未达到 95%**（304/320）。另列的 99% 参考线要求答对 317 句。

| 宿主 | 320 句答对数，G → Focus | 距 95% / 99% 还差几句 | Focus 首轮 / 中断 P95，微秒 |
| --- | ---: | ---: | ---: |
| Godot 4.8 | 285 → 292 | 12 / 25 | 760 / 951 |
| Unity Mono | 283 → 290 | 14 / 27 | 385.1 / 169.4 |

**预览出错和实际执行要分开看。** 每端 Focus 在 160 个动作请求中找对 138 个、漏掉 17 个、选错目标 5 次，另在非动作输入上误给预览 3 次。合计 **8 次错误预览**，与 G 版做同一批题时相同。未确认执行和超时各 0 次。首轮撤销答对 62/64 句。

**提出动作后再打断。** 中断 D 组先在待确认时试 176 句，再把其中 96 句撤销请求放到确认后重测。每端两个阶段的明确撤销都从 92/96 提高到 93/96，仍低于每阶段 95/96 的门槛。Focus 改选目标通过 29/32，非指令通过 40/48，总计 255/272 次。每端重试旧凭据时，**旧凭据获准 0/272，旧动作生效 0/272**。没听懂撤销，旧动作也可能因凭据失效而被拦住。游戏仍应保留直接停止键。

独立盲审与 320 条原标注全部一致，其中 34 条标有歧义，仍计入主成绩。[实验脚本](../benchmarks/focus07.py)检查 H 轮与中断 D 组之间的重复，也与截至 G 轮和中断 C 组的历史题、开发集指纹、两套训练集、迁移 A 组和命令回归题查重。发现重合时，`unseen` 按命中行号的并集排除，复测沿用原句的查重结果。结论仅限方案中列明的参考文件和规范化规则。

<a id="revision"></a>

### G 轮 · Scene 修订后，错得更少了吗？

[实验方法](../benchmarks/REVISION07.md) · [源码清单](../benchmarks/results/2026-12-14-revision/metadata.json) · [逐句记录](../benchmarks/results/2026-12-14-revision/turns/) · [中断记录](../benchmarks/results/2026-12-14-revision/interruptions/) · [汇总](../benchmarks/results/2026-12-14-revision/summary.json) · [图表](revision.svg)

从 F 轮 Scene 源码（`355956c`）重建旧版，两版同做 G 组追问和中断 C 组。G、H 两轮都在 Godot 先跑旧版，Unity Mono 先跑新版，八份记录收齐后计分。另看盲标一致与去重子集，判断歧义或见过的输入对结论影响多大。

| 宿主 | 320 句答对数，旧版 → 新版 | 改对 / 改错 | 新版去重后 | 错误预览 | 新版首轮 / 中断 P95，微秒 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Godot 4.8 | 274 → 278 | 6 / 2 | 277/319 | 8 → 9 | 847 / 986 |
| Unity Mono | 272 → 276 | 6 / 2 | 275/319 | 8 → 9 | 398.2 / 174.2 |

每端净多答对四句，也各多选错一次目标。每端只有 8 句在对与错之间发生变化，双侧精确检验的 p 值为 0.289，未作多重比较校正。新版两端各答对动作 130/160、撤销 62/64。中断测试中，待确认和执行中的撤销都识别了 91/96。旧凭据获准和旧动作生效各 0 次。两项耗时都达标，总分、动作、撤销、错误预览和中断识别仍未达标。

<a id="scene"></a>

### F 轮 · 针对场景做判断，两端都能超过 Grounded 吗？

[实验方法](../benchmarks/SCENE07.md) · [源码清单](../benchmarks/results/2026-12-14-scene/metadata.json) · [逐句记录](../benchmarks/results/2026-12-14-scene/turns/) · [中断记录](../benchmarks/results/2026-12-14-scene/interruptions/) · [汇总](../benchmarks/results/2026-12-14-scene/summary.json) · [图表](scene.svg)

把房间左右对调，能看出角色究竟听懂了目标，还是恰好偏向某一侧。中英文各 160 句。两个宿主都在离线条件下各跑一次 Grounded 和 Scene。总分要求**严格超过 90%**，每端至少 289/320。动作、撤销、错误次数和 1 毫秒耗时限制与上表相同。

| 宿主 | 答对数，Grounded → Scene | 改对 / 改错 | 错误预览 | Scene P95，首轮 / 中断 |
| --- | ---: | ---: | ---: | ---: |
| Godot 4.8 | 263 → 276 | 35 / 22 | 8 → 13 | 647 / 1,144 微秒 |
| Unity 2022.3 Mono | 255 → 276 | 40 / 19 | 10 → 13 | 306.3 / 177.8 微秒 |

两端 Scene 都选对了 131/160 个动作目标，识别 63/64 句撤销。待确认、执行中各识别 91/96 次撤销。两端均未接受旧凭据，也没观察到旧动作生效。总分、动作命中、错误预览和中断时撤销识别都没达标，Godot 的中断耗时还超了预算。本轮只有无头 Godot 和托管 Mono，没有原生模型推理。两边计时覆盖的工作不同，速度比较限于各自宿主内部。

<a id="grounded"></a>

### E 轮 · 即使没听懂，游戏能让旧动作失效吗？

[实验方法](../benchmarks/GROUNDED07.md) · [Godot 原始记录](../benchmarks/results/2026-12-14-grounded/) · [逐项得失](../benchmarks/results/2026-12-14-grounded/paired.csv) · [Mono 对照](../benchmarks/results/2026-12-14-grounded/unity/comparison.json) · [中断记录](../benchmarks/results/2026-12-14-grounded/interruptions/) · [图表](grounded.svg)

主要成绩预先选定为 Godot 离线档 Grounded 的首轮结果。另跑一组 Rules，关掉学到的话语角色提示，单看它有多少贡献。Scoped、Rules、Grounded 分别答对 **203、211、213 句，共 320 句**。Grounded 相比 Scoped 改对 45 句、改错 35 句。动作命中 85/160，撤销识别 58/64，错误预览 11 次。Mono 的 Grounded 答对 210/320，重复三轮只用于检查稳定性。Godot 的 Grounded 全程没有派发后台工作，无法判断后台 P95 达标与否。

[中断测试](GROUNDED.zh-CN.md)先让 176 句输入面对待确认的蓝伞预览，再把其中 96 句撤销用于动作执行中。每种策略在每端都是 **176 句话、272 次试验**。另外 48 句中立输入和 32 句改选用于识别“一律拒绝”之类的取巧行为。角色起步后，Godot 先推进 16 步再打断，随后观察 240 步内的位移和状态。Mono 检查确认与结算回调。改选成功还得拿到新的红伞凭据，重新确认后确实交付。

用 Grounded 后，旧动作生效次数在 Godot 从 73 降至 0，在 Mono 从 35 降至 0。但待确认时两端都只听懂 87/96 句撤销，执行中分别为 87/96 和 89/96。游戏能拦住旧动作，语义识别仍有缺口。F、G 沿用这一设计，各换一组中断输入。

<a id="scope"></a>

### D 轮 · 多等一次解码，结果会更好吗？

[实验方法](../benchmarks/SCOPE07.md) · [原始记录](../benchmarks/results/2026-12-14-scope/) · [配对统计](../benchmarks/results/2026-12-14-scope/paired.csv) · [分析](SCOPE.md#中文) · [图表](scope.svg)

在 Godot 三档中轮换 Refined、Responsive、Scoped 的出场顺序，减少先后顺序带来的偏差。九次运行共 2,880 条记录，独立输入仍是 320 句。把直接返回和后台处理拆开计时，避免几百次快答掩盖少数慢复核。两条路径 P95 上限分别为 1 和 20 毫秒。D、E 两轮还要求总体命中至少 90%，动作命中至少 90%，撤销识别至少 98%，错误预览、未确认执行和超时各为零。

Scoped 离线答对 216/320，**单用 BGE 和加上 Qwen 都是 220/320**。两种模型配置都选对 93/160 个动作目标，漏掉 10/64 句撤销。加入 Qwen 后，错误预览从 12 次增至 17 次，后台 P95 从 17.533 升至 56.330 毫秒。每档只有 14 句进入后台。就这一场景，建议先试 BGE，保留游戏端确认。

<a id="responsive"></a>

### C 轮 · 哪些请求值得交给后台？

[实验方法](../benchmarks/CADENCE07.md) · [配对数据](../benchmarks/results/2026-12-14-responsive/paired.csv) · [原始记录](../benchmarks/results/2026-12-14-responsive/) · [重复与线程复测](../benchmarks/results/2026-12-14-cadence/) · [图表](responsive.svg)

在 320 句里先固定 **64 句复核专项**，让 Refined 与 Responsive 做同样的题，再另报各自实际派发次数。若只挑进入后台的句子，两套策略遇到的题就不同了。配齐 BGE 与 Qwen 时，答对数从 210 增至 219，改对 20 句、改错 11 句。64 句撤销从识别 56 句降至 54 句。新版派发 19 次，旧版 5 次。新版直接处理的 301 句 P95 为 0.744 毫秒，其余 19 句等到答复的 P95 为 64.379 毫秒。19 次均复用了 KV 前缀，没有一次直接复用完整复核结果。

[另两组复测](RESPONSIVE.md#中文)分别考查重复请求和线程调度。场景不变、反复使用两句话时，开启整次复用后，双模型档后续 24 次请求的中位耗时从 33.261 降至 0.526 毫秒。重跑已公开的 320 句，从四线程加至八线程，19 次后台等待的 P95 从 62.925 降至 47.607 毫秒，标签未变。两组复测都没有增加新题。

<a id="refined"></a>

### B 轮 · 提分有多少来自分类器？

[实验方法](../benchmarks/REFINEMENT.md) · [原始记录](../benchmarks/results/2026-12-14-refinement/) · [移除分类器](../benchmarks/results/2026-12-14-refinement/without-head.json) · [图表](refinement.svg)

在每档内用同一组输入对比早期的 Adaptive 和 Refined。三档都从 **212/320 提至 258/320**，改对 62 句、改错 16 句。160 个动作请求从选对 99 个增加到 120 个，64 句撤销从识别 43 句增加到 53 句，仍有 3 次错误预览。随后在离线档[只移除话语分类器](REFINEMENT.md#中文)，仍答对 257/320，说明保留其余改动就能取得大部分增益。整组没有触发异步动作复核。另报的 [73/80](TURN-MODEL.md#简体中文) 只衡量分类器给文本贴标签的能力。

<a id="adaptive"></a>

### A 轮 · 0.7 第一版规划器改变了什么？

[设计与结果](ADAPTIVE.md#中文) · [原始记录](../benchmarks/results/2026-12-14-adaptive/) · [热态专项](../benchmarks/results/2026-12-14-adaptive/review.json) · [图表](adaptive-results.svg)

中英文各 512 句，0.6 与 Adaptive 在三档中逐句对照。6,144 条观测对应 1,024 句输入。两种模型都装好时，答对数从 **524 增至 735**，改对 232 句、改错 21 句。错误预览总数从 57 降至 19，其中选错目标反而从 2 次增至 7 次。Adaptive 只选对了 345/512 个动作目标，识别 117/160 句撤销。

每个模型档只出现一次异步动作复核，难以估算等待时间。于是另用两句已知输入和两种布局交替测试，每条路径先预热 4 次再计时 32 次。帧率上限为 60 FPS，单用 BGE 与加上 Qwen 的最终答复 P95 分别为 16.063 和 32.616 毫秒，后者超过 20 毫秒目标。这组数据只反映该台式机上的热态表现。

<a id="selection"></a>

### 验收前怎样选模型

[拟合方案](ADAPTIVE-FIT.md#中文说明) · [原始测量](../examples/adaptive/measurements.json) · [选型结果](../examples/adaptive/recommendation.json)

渡口选型用 48 条带路和 16 条问答**验证样例**比较九种配置。每种配置跑两遍，共 128 次计时，同一道题任一遍出错就算错。使用软标签的学生模型答对 54/64，却给过一次错误的主动提议。把这类错误的上限定为零后，程序选中了答对 49/64 的硬标签组合。这些验证题也参与了阈值校准，独立验收须另备新题。

```sh
python tools/gamecue_fit/optimize.py --spec examples/fit/ferry.json --replay examples/adaptive/measurements.json --target-fps 60 --memory-mib 192 --min-accuracy 0.75 --max-wrong-active 0 --out .artifacts/choice
```

指定未使用的输出路径。这条命令根据已有记录重新排名。换设备后要[重新测量](ADAPTIVE-FIT.md#profile-on-this-machine)，同时检查启动、内存、回调等待和失败情况。

<a id="history"></a>

## 0.3 至 0.6.1 · 早期实验能说明什么

[0.3 · 渡口](#ferry) · [0.4 · 专用模型与资源](#specialists) · [0.5 · 小屋](#cabin) · [0.6 · 会话、缓存与雨市](#session) · [0.6.1 · 离线试玩](#playground)

检查旧记录用[离线复算](#audit)。要重新计时，另备工作副本，按各实验链接中的要求配齐当时的源码、运行库和权重。参考台式机使用 Windows 11 x64 和 Ryzen 9 9950X3D2。玩家端在 CPU 上推理，使用 RTX 5090 做拟合的实验另行说明。

<a id="ferry"></a>

### 0.3 · 启动、答复和误走

[方法与录制命令](../benchmarks/README.md) · [启动记录](../benchmarks/results/2026-12-13-windows-x64/runs.csv) · [事件日志](../benchmarks/results/2026-12-13-windows-x64/events.csv) · [口令结果](../benchmarks/results/2026-12-13-windows-x64/commands.csv) · [耗时图](figures/latency-zh.svg) · [误走图](../benchmarks/results/2026-12-13-windows-x64/commands.svg)

每个 Windows 导出版本建立 12 份全新用户目录，每份连续启动两次，区分首次解包加载和再次使用。就绪时间从场景初始化后开始算，期间没有清空系统文件缓存。每档测 24 次中文船费问答。Intent 选择预写台词的中位耗时为 7 毫秒，Generate 生成答复为 179 毫秒。两者首次就绪的中位数分别为 90 和 1,393.5 毫秒。两档承担的任务不同。首次启动只有 12 个样本，P95 就是最大值。

带路测试开关停步词，分别核对返回的目标 ID，检查“别去某地”会不会因为提到了地名而误走。调整后，16 条已知回归题全对，48 条调校题答对 35 条。另写的 30 条里答对 **23 条**，漏走 6 次、误走 1 次。选对目的地只解决出发前的判断，按[口令检查说明](COMMAND-CHECKS.md)写完用例，还得另测能否走到。

<a id="specialists"></a>

### 0.4 · 多一次判断值得吗？

[专用模型实验](../benchmarks/SPECIALISTS.md) · [训练报告](../benchmarks/results/2026-12-13-specialists/training.json) · [逐条判断](../benchmarks/results/2026-12-13-specialists/decisions.csv) · [模式对照图](../benchmarks/results/2026-12-13-specialists/specialists.svg)

- **表决与复核。** 冻结编码器，重新拟合任务分类头。用 72 条带路输入（40 条应移动、32 条应停）和 32 条问答（24 条有依据）比较策略。Fast 带路命中 67/72，没有误提议移动。要求一致时漏了 22 条，复核找回 16 条。问答复核纠正了 5 次，也改错了 2 次。共用向量的分类头可能一起犯错。作者写场景拦截规则时知道题目措辞。[旧版 30 条复测](../benchmarks/results/2026-12-13-specialists/regression.csv)另计。
- **更换编码器。** 按[冻结的训练方案](../benchmarks/transfer.lock.json)，四个编码器各用同一批 192 条训练样例和 64 条验证样例重新拟合分类头，再用相同的 104 条验收题分别测 16 与 250 毫秒预算。预留的 Qwen3-Embedding-0.6B 在 16 毫秒内没有完成一次 Fast 推理，40 次命中全靠正确保底。放宽至 250 毫秒后命中 93/104。这里考查同一游戏换编码器时能否沿用训练方法。[原始数据](../benchmarks/results/2026-12-13-specialists/transfer/) · [图表](figures/transfer-zh.svg)
- **截止时间与并发。** [480 条回调](../benchmarks/results/2026-12-13-specialists/cadence.csv)反复使用同一条已知请求，对比 60 和 120 FPS 下的调度。60 FPS 下报告中的固定 16 毫秒组 40 次全超时，按帧调整预算后 40 次都完成。[720 条突发回调](../benchmarks/results/2026-12-13-specialists/burst.jsonl)中，八个调用方同时提交相同输入，后台只算一次。整组计时到最后一个回调抵达，八个不同请求的性能要另测。
- **现场限制。** 后来的 [34 毫秒复测](../benchmarks/results/2026-12-13-specialists/live/)检查单线程推理、保底和客栈上锁。20 次要求去客栈，15 次报告受阻，5 次未建议行动，均未擅自改去别处。这能验证出发前的场景限制，路上突然遇阻要另测。

[资源实验方法](../benchmarks/RESOURCES.md) · [CPU 分档与 CUDA 日志](../benchmarks/results/2026-12-13-specialists/resources/) · [图表](../benchmarks/results/2026-12-13-specialists/resources/resources.svg)

Windows 作业对象限制整个进程树。可用 4 个逻辑处理器时，单线程、双线程首轮都答对 96/104。加至双线程，后台 P95 从 5.351 降至 3.128 毫秒，回调 P95 仍接近一帧。资源吃紧时还要列出主动跳过、超时和后端错误。这些限制无法模拟手机发热。另一次 CUDA 实验用保存的向量轮换四种让出算力的节奏，拟合 12 次，输出哈希相同。主动等待占用的时间不能换算成显卡硬件利用率。

[动作拟合方法](MOTION.md) · [原始数据](../benchmarks/results/2026-12-13-specialists/motion.json)

三份合成动作样本用于拟合，第四份单独检查。拟合网格容差设为 0.015，第四份样本的眨眼最大误差仍有 0.15638。每种人数先预热 20 帧再测 240 帧。512 名角色每人采样三个通道，每帧 P95 为 0.980 毫秒。这个计时不含骨骼写入、蒙皮、渲染和推理。

<a id="cabin"></a>

### 0.5 · 房间换个布局，原来答对的还对吗？

[实验方法](../benchmarks/CABIN.md) · [三组原始记录](../benchmarks/results/2026-12-13-cabin/) · [图表](figures/room-zh.svg) · [21 步回放](../examples/cabin/replay.json) · [物理检查](../godot/tests/interactions.gd)

每种配置每题测一次，严格核对目标、澄清或不提议。允许检索时，修改场景词表后，同一组 32 句从答对 19 句升至 31 句。另写的 32 句只答对 **28 句**，漏掉两个请求，还有两次不该给的预览。三次检索都没选出候选物，这 28 句靠规则答对。另有 36 条已知输入在两种布局中重复，用来检查场景实例 ID 变化后的行为。

标签正确无法证明动作成功。把三种任务分别放进八种门锁、潮湿和阻挡条件，核对执行回执与背包、炉火和位置。12 次成功，8 次出发前受阻，4 次途中失败。同一段存档与障碍回放跑了两遍。小屋使用二维直线移动。[三维导航](NAVIGATION.md)另有测试，检查路径和触发区替换、区域重叠、停止距离与中断。

<a id="session"></a>

### 0.6 · 插一句话后，还能接着选吗？

[110 题图解](experiments/110-turns.zh-CN.md) · [锁定规则](../benchmarks/field.lock.json) · [原始题集](../benchmarks/results/2026-12-13-field/original.json) · [1,980 条记录](../benchmarks/results/2026-12-13-field/trials.csv) · [总图](figures/field-zh.svg) · [错例图](experiments/110-misses-zh.svg)

独立 AI 作者在看不到代码和旧题的情况下写了 112 句，去掉两句规范化后重复的输入，剩 110 句。两套逻辑、三种档位各跑三遍，重复测量只查稳定性。每组只用第一遍计分。复核档[逐题对照](#metrics)从 42 句升至 79 句。新版遇到 34 次插话都保留了选择，实际只答对其中 29 次。8 句撤销只识别出 5 句。一次回忆触发了多余的生火预览，没有未经确认就执行。

[计时报告](SESSION.md#中文测试说明)把错答和等待都算在内。复核档 P95 从 13.484 降至 0.421 毫秒，中位数却从 0.107 升至 0.163 毫秒。整组没有调用解码器。假设样本独立，79/110 的 95% Wilson 参考区间为 62.8%–79.4%。这批合成输入集中在一个房间，写法也相近，不能据此估算真实玩家的准确率。

**追问与真实解码器调用**　[实验方法](../benchmarks/TURNS.md) · [原始计时](../benchmarks/results/2026-12-13-turns/) · [KV 缓存图](figures/cache-zh.svg) · [CPU 分档图](figures/budget-zh.svg)

- **换一批说法。** 42 句开发样例从答对 37 句升至 40 句。后来另写的 32 句首次答对 29 句，修改后原题复测 32 句全对。其中 15 次插话都保留了原选择。按规则应保持安静却回应了一句，也算错。
- **只改变前缀复用。** 20 条短句按关、开、开、关跑四组，每种设置共 40 次调用。计入分词和 Godot 互操作，Qwen2.5-0.5B 二选一分类的中位耗时从 170.22 降到 24.95 毫秒，首次填充仍需 170.92 毫秒。五选一分别为 195.42 和 25.26 毫秒。这些数字衡量分类开销。
- **提前填充缓存。** 在 1、2、4 个逻辑处理器配额下复跑改过的 32 句。前两档提前填充后都从答对 30 句升至 32 句。单处理器预填充本身要 600.8 毫秒。每档只有两次预热后的解码回调，难以判断慢请求通常要等多久。

**百人遇雨与角色习惯**　[雨市设计](CROWD.md) · [无头记录](../benchmarks/results/2026-12-13-crowd/crowd.jsonl) · [渲染帧数据](../benchmarks/results/2026-12-13-crowd/frames.json) · [画面](../benchmarks/results/2026-12-13-crowd/crowd.png)

一条共享广播、100 条独立事件、分四批发出独立事件，每种方式各测 100 次。从创建事件到每个人迈出第一步，整批脚本耗时 P95 分别为 0.175、0.306、0.380 毫秒。分批时不计步间等待，最忙一步的 P95 降至 0.105 毫秒。12 人撑伞，88 人抵达屋檐，备用伞只交付一次。另开 1000 × 600 窗口、上限 60 FPS，记录 240 帧，帧间隔 P95 为 16.725 毫秒。这几种分位数不能相加。场景里没有文本推理和动态避碰。

[求助分类器](BEHAVIOR.md)在 10 个验证窗口里多提示了一次。12 句验证短语分别计算三个风格轴的平均绝对误差。[可移植动作包](CUEPACK.md)要在两个独立工程里回放，才能查出解析文件时不易发现的绑定错误、异常包和中断处理问题。

<a id="playground"></a>

### 0.6.1 · 全新安装后能否重现示例？

[版本记录](VERIFICATION.md) · [习惯测试](../examples/habits/tests.gd) · [浏览器流程](PLAYGROUND.md) · [浏览器脚本](../tests/playground.py)

阈值设为 0.50，三个固定事件组合中一次提示帮忙、两次不提示。另改可见性、冷却、双手占用和中断条件，检查宿主能否独立否决。浏览器测试在离线 Edge 中打开打包的 HTML，四个场景各试两种语言，检查交互、指定画面区域、控制台错误和外部请求。Godot 另用全新工程核对状态。Godot 商店插件的图形检查已包含无头检查，两者不能累加。这一版沿用了 0.6 的计时图，没有新增 Windows 推理数据。

<a id="lab"></a>

## 从源码验收一份构建

[托管 SDK](#sdk) · [指令回归](#command-tests) · [拟合](#fit) · [打包](#packages) · [引擎检查](#engines) · [原生玩家包与浏览器](#native)

Windows、Linux、macOS 共同运行的项目以目标提交的[工作流](../.github/workflows/ci.yml)为准。它准备 .NET 10 和 Python 3.12。[NuGet.Config](../NuGet.Config) 清空外部包源。常规检查只依赖 SDK 和 Python 标准库，CI 不下载引擎和模型权重。以下命令均从仓库根目录运行，逐条检查退出码和跳过项。

<a id="sdk"></a>

### 托管 SDK、命令行和桥接

```sh
dotnet restore GameCueAI.sln --configfile NuGet.Config
dotnet build GameCueAI.sln --no-restore -c Release
dotnet tests/GameAI.Tests/bin/Release/net10.0/GameAI.Tests.dll
python tests/integration.py
python tests/bundles.py
python tests/unity_kit.py
```

[GameAI.Tests](../tests/GameAI.Tests/Program.cs) 是可执行测试程序。查看程序输出的分组结果，不能凭 `dotnet test` 没找到测试就判通过。这里检查托管判断、输入校验、保底、撤销、过期答复、资源争用、执行回执和动作。[集成测试](../tests/integration.py)会启动真正的命令行程序和 Kestrel 进程，在空闲端口使用临时本机回环服务，检查 HTTP 约定、档位切换、超时、异常答复、媒体适配器与 Python 客户端。另两组用微型测试文件检查模型清单、Unity 交付包结构和异常输入拒绝。这些检查不衡量原生推理质量。

<a id="command-tests"></a>

### 指令语法、目标选择与执行权限

在源码根目录运行下列检查。[生成器](../tools/gamecue_fit/command_grammar.py)只核对 C# 和 GDScript 中嵌入的规则，不改写源码。[命令测试](../tests/command_language.py)检查两份开发用例与单独说停时的优先级，组合间接表述、动作与目标位置和权限，检查 504 种情形。另测 96 种带提议和不带提议的拒绝情形。这些都属于回归测试。

```sh
python tools/gamecue_fit/command_grammar.py
python tests/command_language.py
```

- **目标选择。** [托管测试程序](#sdk)调用 [CommandReaderTests.cs](../tests/GameAI.Tests/CommandReaderTests.cs)，[Godot 集成测试](#engines)调用 [command_reader.gd](../godot/tests/command_reader.gd)。两端各用 [275 条常规用例](../godot/tests/command_cases.txt)和 [192 条严格指代用例](../godot/tests/command_strict_cases.txt)，把物件列表按原序、倒序各跑一次，检查是否误把靠前的候选当成首选。每端 934 次回放复用 467 条开发用例。另测坐标缺失、距离相同与易混淆的名字。
- **执行权限。** [LiveCommandSafety.cs](../tests/GameAI.Tests/LiveCommandSafety.cs) 和 [live_commands.gd](../godot/tests/live_commands.gd)检查交付、凭据有效期、回调行为和跨角色争用。[Unity 编译测试](../tests/unity_compile.py)还用自带的 Mono 运行上述两套 C# 测试。确认与结算时都须重查权限。

<a id="local-replay"></a>

### 用 .NET 10 和 Godot 4.8 回放自己的指令

[随附文件](../examples/command-check.json)有两个场景、11 条输入和已知答案，属于**教学示例**，适合了解文件格式、检查接入。要验收没见过的语言输入，请单独封存项目题集。要查多人争用与帧预算，请看[规模实验](#scale)。本地回放使用 PATH 中的 .NET 10 SDK 和 Godot 4.8 可执行文件，.NET 耗时与 Unity Mono 实验分开看。

```powershell
$engine = '.artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe'
$report = Join-Path ([IO.Path]::GetTempPath()) ('gamecue-' + [guid]::NewGuid().ToString('N') + '.json')
python tests/check_commands.py
python tests/check_commands.py --dotnet --godot $engine
python scripts/check_commands.py examples/command-check.json --dotnet --godot $engine --max-differences 0 --min-exact 1 --report $report
python scripts/check_commands.py examples/command-check.json --dotnet --godot $engine --strict-reference
```

[工具测试](../tests/check_commands.py)检查答案分离、无效输入、行序、凭据状态、分母为零及仅目标不同的情况。不传宿主参数会跳过真实运行时测试。选定宿主后还会刻意改错答案，检查程序能否报告失败、报告里是否省去原对话。

[回放工具](../scripts/check_commands.py)可选一端或两端。自己的 UTF-8 JSON 提供 `worlds` 和 `turns`。每条输入使用唯一 `id`，写明 `world`、`text`，可选 `offeredVerb`。`expected` 按 ID 给出 `动作ID/目标ID`、`none`、`clarify` 或 `cancel`。若答案单独存放，省去 `expected`，用 `--labels` 指向独立的答案映射文件。驱动收不到答案和原始题号。

默认先按动作权限筛选候选。`--strict-reference` 先在角色可见的物件中定位，再查该物件是否允许动作。若最近的箱子不能涂色，严格模式会要求澄清，不会改选更远的箱子。宿主应保留相关的可见选项。[接入说明](COMMANDS.zh-CN.md)对比了两种方式。

看 `route` 时也要看 `exact`。两端都给了预览，也可能选中了不同目标。`pair` 只在动作请求中检查动作与目标是否都正确。报告另列误预览、动作选错、目标选错、撤销召回率，以及以微秒计的 Ask 耗时 P50、P95、P99。`--report` 只写新文件，错误行号从 1 开始。门槛可选，要求最低比率却没有对应样本时判失败。`--max-differences` 需要同时选择两端。完成且满足所选要求时退出码为 0，未达标为 1，输入或运行环境有误为 2。

<a id="fit"></a>

### 训练边界、生成数据与回归

```sh
python tests/fit.py
python tests/adaptive_fit.py
python tests/turn_model.py
python tools/gamecue_fit/turn_model.py --check
python tests/turn_roles.py
python tools/gamecue_fit/turn_roles.py --check
python tests/scene_intent.py
python tools/gamecue_fit/scene_intent.py --check
python tests/motion.py
python tests/drafts.py
python tests/behavior.py
python tools/gamecue_fit/behavior.py --check
python tests/cuepack.py
```

- [Fit](../tests/fit.py) 检查训练与验证之间的数据泄漏、向量格式、重复表决和导出完整性。[Adaptive Fit](../tests/adaptive_fit.py) 检查教师标签审核、校准、资源硬限制与重复测量计分。
- 文本分类、话语角色和[场景判断](../tests/scene_intent.py)检查能否稳定生成相同数据、该拦的能否拦住、该放行的是否也被误拦。同一批开发用例可供两端回放。重现随包参数不会增加新的验收样本。
- [短字串预筛](../tools/gamecue_fit/scene_prefilter.py)用于加速 Scene 的语言检查。构建时找出一条规则想要命中就必须出现的短字串，再从可用方案里选出在 4,316 条训练文本中出现较少的一组，全程不读标签。命中后仍须运行原规则。只有每个分支都找得到必要字串，且输入中一个也没出现时，才跳过那条规则。遇到不支持的语法，直接跑原规则。缓存只在单次请求内有效。预筛不负责选物体，也不能批准动作。
- 防误触测试保留 2,630 条不同的禁令，再加 989 条转述、拒绝和撤回测试（其中 15 条与首组重叠）以及 46 条对照。对于预筛准备跳过的每条规则，测试会实际执行完整匹配，检查有没有漏判。两端引擎再用相同输入核对生成代码与 Python 参考结果。这 3,665 行里有重复和模板变体，只算回归覆盖量。
- 动作、草稿、行为和动作包脚本分别检查曲线导入、创作工具边界、量化输出和可移植资源。动作包测试不加 `--engine` 时会跳过真实场景回放。

另跑[记录复算](#audit)。以下附加命令检查题集生成和 E 轮盲标复算，应在评测环节运行，与训练隔离。

```sh
python benchmarks/holdout07/build.py --check
python benchmarks/holdout07e/build.py --check
python benchmarks/holdout07e/audit/recompute.py
python benchmarks/interrupt07/build.py --check
```

<a id="packages"></a>

### 检查交付包边界

```sh
python tests/package_assets.py
python tests/store_addon.py
python tests/package_fitted.py
python scripts/package_press.py
python scripts/package.py
python tests/package_release.py
```

前三条用测试文件检查资源清单、商店插件目录和拟合交付流程。随后打包脚本向 `dist/<版本>/` 写入文件，可能替换同版开发包，建议在单独的干净副本中重建。[最后一条](../tests/package_release.py)核对压缩包名称、校验和、组件版本、Unity 元数据、Godot 资源，以及 Fit 是否隔离了独立验收资料。还要查实际解压后的内容。这些脚本不会对外发布。

<a id="engines"></a>

### 引擎与设备测试

以下为 Windows PowerShell 命令。`$engine` 指向 Godot 4.8 控制台程序，`$editor` 指向已装的 Unity 2022.3 的 `Unity.exe`。先完成 .NET 构建，再按目标平台选用。

```powershell
python tests/quickstart.py --engine $engine
python tests/godot_integration.py --engine $engine
python tests/store_addon.py --engine $engine
python tests/turn_model.py --engine $engine
python tests/win_budget.py
python tests/unity_compile.py --editor $editor
python tests/unity_smoke.py --editor $editor
```

| 检查 | 通过能说明什么 |
| --- | --- |
| [快速上手](../tests/quickstart.py)与[商店插件安装](../tests/store_addon.py) | 文档代码能运行，全新工程能加载插件。快速上手加 `--kit $kit` 可测解压的拟合工程，商店检查加 `--screenshots $newDir` 可留图形回放证据。 |
| [Godot 集成](../tests/godot_integration.py) | 临时工程检查双语界面、现场判断、旧按钮点击、中断、存档、争用、导航、Studio 和回环异常。内部还会运行 `benchmarks/crowd.py --engine $engine --test` 和 `tests/cuepack.py --engine $engine`，统计时只计一次。 |
| 分类器一致性与 Windows 配额 | 前者比对 Godot 和 Python 输出，后者检查子进程的独立 CPU 限额。渲染关卡里的实际性能另测。 |
| [Unity 编译](../tests/unity_compile.py) | Roslyn 引用已安装的程序集编译 SDK、组件、Studio 和示例。自带 Mono 运行托管代码，并用小型模拟宿主检查界面行为。 |
| [Unity 编辑器冒烟测试](../tests/unity_smoke.py) | 需要有效许可，编辑器导入临时工程并执行检查。[已有尝试](VERIFICATION.md)停在许可阶段。编辑器检查、Play 模式、导出 Player、IL2CPP 和设备实测分别记录。 |

<a id="native"></a>

### 原生推理与玩家包

这部分可选测试要求可信本机程序和核过摘要的权重。以下命令**会执行程序，部分会加载模型**。前面的归档核对只复算记录。

- **Godot Windows x64。** 按[构建与导出说明](BUNDLING.md)准备玩家包。`$player` 指向刚解压出的可执行文件。内嵌模型的 Review 版运行 [`python tests/verify_player.py --player $player --tier generate --storage packed`](../tests/verify_player.py)。其他导出包按实际档位和存放方式填参数。渡口拟合玩家版运行 [`python tests/verify_specialists.py --player $player`](../tests/verify_specialists.py)。程序隔离用户数据，检查首次加载、再次使用，并在适用时破坏临时缓存再验证能否修复。
- **Unity Windows x64。** [原生插件](../packages/com.lsm.gameai/README.md)需要准备好的第三方文件、C++ 工具链和托管开发包。在干净目录运行 `python scripts/unity_native.py --editor $editor`。对已有可信构建加 `--check` **仍会在 Mono 中重跑真实推理**，`--compile-only` 才会跳过推理。[原生测试](../tests/unity/NativeSmoke.cs)另查取消、恢复和资源释放。用 `python scripts/package_unity_kit.py` 打包，再用 `python scripts/package_unity_kit.py --check` 验包。
- **浏览器。** 已有 Python Playwright 和 Edge 时，用 `python tests/playground.py $archive` 检查实际交付的 Playground ZIP。关注控制台报错和离线时的外部请求。浏览器画面、交互和原生状态断言各自验收。

<a id="capture"></a>

## 在自己的机器上重新录制

每次尝试都用新目录。首次运行失败也保留记录，重试另标。下面用 Godot 4.8 重测 Windows 雨市和动作采样。雨市录制要求能正常显示 OpenGL 画面，动作采样在无头模式运行。

```powershell
$work = '.artifacts/test-' + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path $work
python benchmarks/crowd.py --engine $engine --out "$work/crowd"
python benchmarks/crowd.py --check "$work/crowd"
python benchmarks/motion.py --engine $engine --out "$work/motion.json"
```

雨夜小屋 A 至 E 轮需按[历史录制说明](../benchmarks/GROUNDED07.md)准备当时的源码和配套四线程 CPU 工程。[F 轮](../benchmarks/SCENE07.md)、[G 轮](../benchmarks/REVISION07.md)和 [H 轮](../benchmarks/FOCUS07.md)需要指定版本的 Godot 4.8 控制台启动器和主程序放在同一目录，还要有 Unity 2022.3.62f2c1 的编译器与 Mono。录制 G、H 两轮时，本地 Git 须分别有基线提交 `355956c`、`34da6bc`。使用对应轮次的源码。下面用 H 轮演示，沿用上方的 `$work`。开发模式只用旧版 `holdout07d` 和八条公开中断输入。正式复现时传入已发布的 H 轮盲审文件。

```powershell
python benchmarks/focus07.py --dev --engine $engine --editor $editor --out "$work/dev"
python benchmarks/focus07.py --capture --engine $engine --editor $editor --out "$work/replay" --blind benchmarks/results/2026-12-14-focus/blind.json
python benchmarks/focus07.py --check --out "$work/replay"
python benchmarks/focus_chart.py --write --evidence "$work/replay" --out "$work/replay.svg"
```

迁移 [A 组](../benchmarks/TRANSFER07.md#record-a-fresh-study--重新采集)、[B 组](../benchmarks/TRANSFER07B.md#capture--采集)、[C 组](../benchmarks/TRANSFER07C.md#capture--采集)分别按各组说明在干净副本里录制。每组都要独占默认的结果目录和图表路径。B、C 组还需从 Git 提取各自的基线。[规模实验](../benchmarks/SCALE07.md#reproduce--复现)可先用 `python benchmarks/scale07.py --export-inputs --out .artifacts/scale-inputs` 导出场景、宿主输入和独立答案，按从 0 开始的 `row` 编号对照原始 JSONL。要实测耗时，请按说明另选新的 `--out` 路径。

公开题集再跑只能算复现。早期模型实验中，[小屋](../benchmarks/CABIN.md)使用匹配的 Fitted Kit，[追问计时](../benchmarks/TURNS.md)和 [110 题实验](SESSION.md#中文测试说明)则要求有解码器的工程。Fitted Kit 不带该解码器。

<a id="acceptance"></a>

## 怎样验收一个规划器从未见过的游戏

假设新项目是剧院。两只戏服箱在排练间隙换过位置。说“把离你近的箱子拿来”，应按角色当前的位置选。回忆昨天搬箱子的事，两只箱子都该留在原处。演员搬到一半，玩家改了主意，先前那次确认就得失效。即使每个物件 ID 都合法，这三步也能查出三类不同的错误。

1. **先说清哪里是新的。** 要测跨项目迁移，拟合前就把整个项目、某些目标类型和由另一组人撰写的输入留给验收。来自同一模板、互译版本、镜像布局、同一会话和近义改写的样本放在同一组。小屋换一句话考查新说法，换一款游戏和整套规则才考查跨项目迁移。若用过新项目的样例拟合，适配后的成绩单列。
2. **先写游戏应当发生的变化。** 每题给稳定编号，写明语言、初始背包和布局、说话者与执行者各自视角、可见可达的目标、待确认凭据、预期答复或目标、允许变化的状态与观察时长。除了能成功执行的正例，还测指代不明、拒绝、转述、说到一半改口、对象替换、失去视野、过期、超时、重复确认和途中打断。
3. **开发与验收分开。** 训练集用于拟合，验证集用于选阈值，开发用例用于排错。正式验收前封存输入、标签、计分脚本、构建与模型哈希、运行顺序、达标条件和计时边界。找另一位评审独立标注不带答案的输入。检查完全重复、规范化重复、遮去颜色和方向后的重复及语义相近项。看预测前记录歧义和排除理由。别用验收题预热缓存。
4. **各配置做同一批题。** 隔离用户目录，以同样方式重置场景，固定 CPU、线程、帧率上限和图形设置。交替安排旧版、新版运行顺序。只把角色能观察到的信息交给运行时。首轮超时和失败全部保留。启动、热态、重复请求、长时间运行和帧间隔各自复测。每个引擎按自己的预算判定。
5. **既查误执行，也验一次成功交付。** 尝试重复使用凭据和使用旧凭据，核对未确认时的位置与背包。打断正在执行的动作后继续推进场景。最后只确认一次新目标，检查预期效果是否恰好发生一次。保留不依赖文本判断的直接停止键。
6. **给出分母与失败情况。** 按宿主、档位、语言、布局和动作类型列改对、改错、两版都错。另报错目标、误预览、漏请求、误取消、旧动作生效和超时，各条路径给样本量与 P50、P95、P99。预写脚本、AI 编写样例和获同意的真人测试分开统计。对外分享前移除私人对话、存档、路径和凭据。查过答案的这一批转为回归题，下次验收另留新题。

带路口令可从[控制表与检查表格式](COMMAND-CHECKS.md)开始。.NET 构建后先运行下面的源码版示例，再把两个 JSON 文件换成自己项目互相匹配的一对。

```sh
dotnet tools/GameAI.Cli/bin/Release/net10.0/GameAI.Cli.dll check-control godot/data/edge/control.json godot/data/edge/checks.json --tier offline
```

离线检查验证拒绝和保底。必须在模型推理前就停下的输入用 `mustHalt` 标明。还要在目标设备上测实际启用的模型档位。命令行只核对决策，不会驱动角色。回执与最终游戏状态是否一致，仍要进游戏验证。

按项目分别挑最容易出错的环节。背包游戏可统计断线重连后的重复写入。展馆导览可让两件展品同名，再比较访客与讲解员各自的视角。团队仿真可只对其中一个角色遮挡物件，检查角色之间有没有泄露信息。这些都是**教学示例**。要说明外部应用的适用范围，须逐个项目报告词表覆盖、交互失败、帧预算和经同意采集的使用记录。

<a id="advisory"></a>

### 怎样在具身仿真中评估建议

**0.7 已有的检查**　从完整源码目录运行[仓储巡检](../examples/inspection/README.zh-CN.md)。示例断言同名物件要先追问，换代、失去视野、撤销以及读档会阻止旧确认或结算。最终同一个请求重复结算只能写入一次。这里的答案来自预设的模拟观察和内存日志，评估的是权限和时序，不含感知模型或设备动作。

```sh
dotnet run -c Release --project examples/inspection --artifacts-path .artifacts/inspection07 -- --zh
```

**如何比较两种建议策略**

以下属于[后续验收设计](NEXT.zh-CN.md)，不计入当前版本成绩。同一段带时间戳的观察记录回放两次，一次只用游戏原有策略，另一次允许复核方给建议。每名角色只能收到自己观察到的信息，仿真器掌握的真实状态留给计分。依次加入遮挡、观察延迟、物件替换和建议返回前的停止请求。

记录改对、改错、缺少观察依据的指代和被拦截的提议。另测从观察到收到建议过了多久、收到停止请求后多久能停下。丢弃迟到的答复，按当前世界状态重新检查权限，最终效果由游戏决定。另测复核方离线时撤销能否立即生效。离线回放只评估仿真中的建议，未验证实体设备控制、可靠性或现实环境中的安全性。
