# 分工与改口 · Assignment contrasts

仅供开发回归。两个虚构场景共 80 组手写对照，中文和英文各 40 组。每组两条独立对话，一条要求准确提议，另一条要求暂缓或主动取消。共计 160 条，含 32 条有前文的对话。相邻语义和中英版本彼此相关，不能据此推断玩家准确率或用作盲测、发行验收。

Synthetic development checks only. The 80 handwritten pairs split evenly between English and Chinese. Each contains a request and one hold or withdrawal. The 160 conversations include 32 with a prior turn. Related variants and translations cannot establish player accuracy or qualify a release.

## 场景契约 · Scope

| 场景 / Scene | 可控队友 / Actor | 其他玩家 / Other | 对象 / Targets | 能力 / Actions |
| --- | --- | --- | --- | --- |
| 艇库 / Boathouse | 小芮 Rui | 阿凯 Kai | 白艇、橙艇 / white and orange dinghies | 冲洗、充气 / rinse and inflate |
| 剧场后台 / Backstage | 小妮 Nia | 阿帕 Pat | 月亮灯、星星灯 / moon and star lamps | 测试、充电 / test and charge |

两件物品同时可见、等距，每件都能执行本场景的两种操作。一次只提议可控队友现在能做的一件事。不能预约稍后的动作、替别人做分内的事、转派、提醒或自行接管玩家的任务。未闭合的引语延续到本条输入结束。开场请求已经确认，尚未写入。每条对话从空白状态重新开始，不继承上一题的上下文。

Both objects are visible, equidistant and eligible for both actions. The controlled teammate can propose one immediate action. Scheduling, taking someone else's job, delegating and sending reminders are unavailable. An open quotation extends through the end of the utterance. Each conversation starts fresh. Where present, the opening request is confirmed and still unsettled.

| 每类 16 组 / 16 pairs per topic | 关键区别 / Contrast |
| --- | --- |
| `time` | 现在准备明早用的物件，或明早才操作 / prepare now for tomorrow or act tomorrow |
| `role` | 我、别人、明确交给你 / speaker, other player or controlled teammate |
| `speech` | 转述结束后重新下令，或仍在引述、假设 / direct restart, quotation or hypothetical |
| `final` | 纠正目标，或最终撤回 / corrected target or final withdrawal |
| `context` | “按原定”“另一个”的末句不变，仅增删前文 / identical continuation with or without its antecedent |

## 复核 · Reproduce

使用 Python 3.11+ 在仓库根目录运行。前两条仅检查数据与整组计分。最后一条使用可信的已构建开发包，记录目录须为新目录。Godot 使用 `--host godot --engine PATH`。Unity 使用 `--host unity --editor PATH`，只测编译器与 Mono。

Run from the repository root with Python 3.11+. The first two commands check the data and pair accounting without an SDK. The third requires a trusted built developer bundle and a fresh output directory. For Godot pass `--host godot --engine PATH`. Unity uses `--host unity --editor PATH` for the compiler and Mono only.

```sh
python -ISB -X utf8 v1/development/assignments/assignment_cases.py
python -ISB -X utf8 v1/development/assignments/test_assignments.py -v
python -ISB -X utf8 v1/development/assignments/check_assignments.py --developer DEVELOPER --host dotnet --record assignments-01
```

`assignment_cases.freeze()` 固定了两个场景、对话、答案和时序，SHA-256 为 `aec0003dcec85a7e04620d7ebd799ffff21900ae0ae81420ce13a71aafe2df79`。探针只接收场景、各条 `inputs` 的五个公开字段和时序。检查器保存 `fixture.json`、宿主轨迹和报告。任何差异均以非零状态退出。

The digest covers worlds, conversations, labels and schedules. The probe receives only the worlds, the five public input fields and schedules. The runner saves the fixture, trace and report, then exits nonzero on discrepancies.

## 判读 · Scoring

- `passivePairs.groups.overall.passed` 的分母为 80。组内两边须通过全部 `passive` 检查，包括前文。全部暂缓或全部提议都只能通过 0 组。Each pair requires both complete passive decisions, including the opening. Always holding or always proposing earns zero pairs.
- `schedules.passive` 只计 160 条。80 条 `preview` 必须命中动作与实例。64 条 `hold` 仅接受 `none` 或 `clarify`。16 条 `cancel` 必须明确撤回。误撤回记 `falseCancel`。These counts distinguish exact requests, abstentions and active cancellations. An incorrect cancellation fails a hold.
- 采用 Relay 的六套时序与检查函数。另看 `schedules.all.wrongWrite` 和 `withoutAuthority` 区分全批准下写错与未授权写入。Six Relay schedules exercise simulated writes. Review wrong writes under full approval separately from writes without authority. Extra schedules do not add samples.
