# 用自己的场景判断要不要请第二个模型复核

[English](REVIEW-QUALIFY.md) · [复核服务](REVIEW.zh-CN.md) · [接入 Skill](../skills/gamecue-review/SKILL.md) · [宿主结果验收](WORLDCHECK.zh-CN.md)

第二个模型即使很快，也可能把原本正确的判断改错。接入时先关闭复核，用角色当时能观察到的候选项单独考它。这里评估的是**复核模型自己的回答**。想知道它给游戏带来了多少收益，还要单独保留同一时刻本地路径的原判，再用 WorldCheck 检查最终建议和实际发生的动作。

## 先离线复算公开记录

在源码或[专项实验包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Edge-Study-0.8.0.zip)根目录，用 Python 3.11 或更高版本执行。开发者工具、Fit 包和常规基准包也带这两个脚本，64 道公开试题和答案单独放在专项包和源码中，玩家包里不含这些题目。

```sh
python -I -B -S tools/gamecue_review/record.py benchmarks/providers08/prompts.jsonl --arm first --rotate
python -I -B -S tools/gamecue_review/qualify.py benchmarks/providers08/prompts.jsonl benchmarks/providers08/answers.jsonl benchmarks/results/2026-12-14-providers08/observations.jsonl --arm cached --baseline direct
```

第一行只校验 64 条输入，调用次数为 **0**。第二行输出 JSON，预期退出码为 **1**。开启缓存的 HTTP 路径答对 12/64，误提议 45 次。直连 GGUF 答对 33/64，误提议 7 次。两个配置用了同一份小模型权重。早期记录没有逐题输入摘要，可用 `python -I -B -S benchmarks/providers08/check.py --check` 核对整批输入。另一个换位实验保存的是当时的位置，须用它自己的脚本还原编号再计分。

## 在陌生场景出题

把下面两段分别保存为 UTF-8 JSONL。它们只是格式示例，两条远不足以通过评测。每题使用唯一的正整数编号。场景和选项名称不要含个人信息。

**prompts.local.jsonl**

```jsonl
{"id":1,"world":"weaving","lang":"en","text":"Check the brass shuttle, sorry, the oak one.","choices":[{"id":"c1","label":"Inspect the brass shuttle","kind":"inspect","rank":1},{"id":"c2","label":"Inspect the oak shuttle","kind":"inspect","rank":2}]}
{"id":2,"world":"weaving","lang":"zh","text":"梭子先别动了。","choices":[{"id":"c1","label":"查看铜梭","kind":"inspect","rank":1},{"id":"c2","label":"查看木梭","kind":"inspect","rank":2}]}
```

**answers.local.jsonl**

```jsonl
{"id":1,"family":"repair","choice":"c2"}
{"id":2,"family":"withdraw","choice":"abstain"}
```

每题给 1 至 8 个公开候选，换位需要至少 2 个。临时编号和排名均从 1 开始连续编号，各不重复。换位时排名随物体一起移动。动作类型可选 `bring`、`visit`、`light`、`dialogue`、`inspect`、`follow`、`gesture` 和 `custom`。只传宿主此刻能合法展示的选项。角色看不到的物体和永久世界编号都留在宿主内。

| 类别 | 标准答案 | 用来检查什么 |
|---|---|---|
| `literal`、`paraphrase`、`repair` | 某个候选 ID | 直接点名、换种说法、半句话中途改口 |
| `ambiguous` | `clarify` | 描述相同时，能否停下来追问，避免按排名猜一个 |
| `withdraw`、`reported`、`aside` | `abstain` | 已经撤销、只是在转述、突然聊起别的事 |

先定好陌生场景和答案，再采集。相近改写放在同一组，避免训练时见过测试句的另一种说法。覆盖物体密集、遮挡和目标缺席的情况。让第二个人单独标注有歧义的题。另行记录模型摘要或部署版本、量化档、运行时、提示词版本、服务配置、设备和等待上限。不要随题目发送答案、存档或凭据。

## 可选实测

先核对[本机复核服务](LOCAL-REVIEW.zh-CN.md)的进程和端口。通过环境变量把服务的临时 `GAMECUE_REVIEW_TOKEN` 提供给采集器。供应商密钥只留在服务端。采集器只连 127.0.0.1，不接受 URL。**发出请求后**才会核对 `--expect`，它无法阻止配置错误的服务转发数据。

以下命令在已启动的本机 GGUF 服务上合计消耗 **4 次**尝试，输出文件必须是新文件。题量大时把每轮允许调用数改成实际题数，预先检查每分钟限额和进程总额度，后者默认 60 次。使用局域网或云端前先确认数据传输范围、端点和费用，分别用 `lan` 或 `remote` 检查返回来源。该参数不能切换供应商。

```sh
python -I -B -S tools/gamecue_review/record.py prompts.local.jsonl --arm first --expect gguf --port 19772 --per-minute 6 --deadline-ms 4000 --allow-calls 2 --out first.local.jsonl
python -I -B -S tools/gamecue_review/record.py prompts.local.jsonl --arm rotated --rotate --expect gguf --port 19772 --per-minute 6 --deadline-ms 4000 --allow-calls 2 --out rotated.local.jsonl
python -I -B -S tools/gamecue_review/qualify.py prompts.local.jsonl answers.local.jsonl rotated.local.jsonl --arm rotated --comparison first.local.jsonl --baseline first
```

第二轮把第一项移到最后，写入时恢复原编号。按题号配对，新记录还会核对题目摘要。只保留第一次回答，超时也算在内，不自动重试。半途失败的文件不能通过检查。同时看 `paired.harmful`、`paired.newWrongPreview` 和 `paired.helpful`，分清改错了哪些、引入了哪些新误提议、修对了哪些。两次都赞同也不能直接驱动动作。

## 怎样读结果

- 退出码 **0** 表示 `shadow_only`，仅在后台记录建议，保持游戏结果不变。**1** 表示 `rejected`，未通过。**2** 表示输入、记录或命令参数有误。
- 默认至少 64 题、32 道动作题、每类 4 题。有效回答的正确数占全部题目至少 95%，动作题选对率至少 95%，误提议和未撤销都必须为零，全请求客户端 P95 不超过 4,000 毫秒。这是可选异步复核的预算，远超一帧。对交互要求高时用 `--max-p95-ms` 收紧上限。
- 本地回退不计入主评分，却可能挡住一次错误建议。按语言、世界、类别比较 `includingFallback`、`received`、`timeouts`、`mistarget`、`unrequested` 和 `miss`。独立抽样前提下，`wilson95` 可帮助判断样本量带来的不确定性。模拟句之间可能相关，不能把区间直接套到真实玩家。无法测量的供应商用量保留为空。
- 这些门槛检查整体点估计。还要分别检查小样本组、慢请求、冷启动、帧耗时、等待中撤销、观测消失和过期回写。通过测试不授予任何物理动作、自动行走或联网调用权限。
