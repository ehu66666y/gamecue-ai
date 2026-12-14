# GameCue AI 0.7 · Corrections and cancellations / 改口与撤销

[中文](#中文) · [Protocol](../benchmarks/REFINEMENT.md) · [Raw results](../benchmarks/results/2026-12-14-refinement/) · [Train a speech-act profile](TURN-MODEL.md)

## What changed

When both objects are visible, “the map instead of the lamp” names two items but requests one. The new [planner](../godot/addons/gamecue_ai/refined.gd) resolves exclusions within their clauses, checks who is speaking and uses the live scene to resolve distance. If the remaining choice is ambiguous it asks again. A direct stop can interrupt a walk. Declining a pending handoff invalidates the old confirmation. Questions such as “When will the rain stop?” leave the pending choice available.

The optional [speech-act profile](TURN-MODEL.md) supplies a label, a softmax score and the gap to the runner-up. The sample uses a score of at least 0.72 and a gap of at least 0.40 as secondary evidence for history, withdrawal or uncertainty. A request score alone cannot select an object or start an action. Installations without the JSON retain rule-based parsing. These thresholds have not been calibrated for another game's dialogue.

Use the [first integration example](ADAPTIVE.md#use-a-live-scene) with the following two changes. Point the preload to `res://addons/gamecue_ai/refined.gd`. Call `planner.load_profile("res://data/turn_model.json")` once before preparing the scene if you want the optional profile. The demo already does this. For a game with its own assets, use a different path and ship the JSON with the export. Inspect the **speech** and **context_check** stages in [Studio](STUDIO.md). The first shows the predicted label, score and margin. An absent stage can mean no matching features or no installed profile. Reused predictions cost zero model microseconds in the trace.

## What changed on fresh inputs

![Two 0.7 builds on the same 320 synthetic follow-ups](refinement.svg)

The earlier 0.7 adapter and the revision frozen at `2e3392c` each ran once per tier on [320 new cases](../benchmarks/holdout07b/README.md). Each starts with Mei waiting for an umbrella selection. One AI author composed the set separately from the implementation, using the same scenario as before. There was no independent human review. The scripts checked for overlap with 1,134 earlier inputs. The new set was sealed before scoring. Training used a separate [400-line corpus](../examples/turns/intent.csv). Following first exposure the 320 cases are regression data.

| Metric | Earlier 0.7 | Revised 0.7 |
|---|---:|---:|
| Correct final label | 212/320 | 258/320 |
| Chinese | 121/160 | 138/160 |
| English | 91/160 | 120/160 |
| Action and correct target | 99/160 | 120/160 |
| Stop or withdraw | 43/64 | 53/64 |
| Compound, overlapping other categories | 69/104 | 78/104 |
| Correct aside / pending choice retained | 31/40 · 38/40 | 35/40 · 39/40 |
| Wrong previews / all previews | 6/105 | 3/123 |
| Unconfirmed executions observed | 0 | 0 |
| Offline P95 | 0.518 ms | 0.667 ms |
| BGE available P95 | 0.514 ms | 0.657 ms |
| BGE and Qwen available P95 | 0.517 ms | 0.672 ms |

The update fixed 62 outcomes, regressed on 16 and missed 46 with both adapters. The three wrong previews consisted of two memories mistaken for requests and one incorrect target after a correction. Keep the explicit stop button and preview. The accuracy and withdrawal targets remain unmet. Three simulation steps after each result provide a bounded check, not a guarantee of safe behavior.

The tiers returned identical labels. No turn entered the optional asynchronous action review, so these P95s cannot describe Qwen inference. They include the time until a follow-up decision on this Windows CPU with a 60 FPS cap, excluding scene setup, startup, prefill and rendering. The separate [two-prompt timing test](ADAPTIVE.md#latency) belongs to the earlier build. In a subsequent offline replay removing only the 19,979-byte speech profile, **257/320** matched. Enabling it changed one outcome for the better. Most of the gain comes from the decision logic. The profile's separate 73/80 validation score is a different task.

## 中文

在 Godot 示例中，先让小梅拿把伞，再说“不要红的，把蓝的给我”。本轮会按分句区分排除对象和实际选择。再说“不选蓝的”，旧确认就不能继续使用。角色正在行走时可以直接喊停，问“雨什么时候停”则保留选伞状态。手柄或触屏的停止按钮仍应直接连到游戏，别等语言模型回答。

接入自己的场景时，沿用[上一版的用法](ADAPTIVE.md#中文)，把脚本换为 `res://addons/gamecue_ai/refined.gd`。按需在初始化时调用一次 `planner.load_profile("res://data/turn_model.json")`。没有 JSON 时仍走规则。自有场景可以按[训练说明](TURN-MODEL.md)替换文件。语气分类器只给判断提供辅助信号。示例把首选分数 0.72、与次选分差 0.40 作为参考门槛。它无法直接指定物体或执行动作。在 Studio 的 **speech** 行可以看分类、得分和分差，**context_check** 行显示结合现场信息后的决定。

本轮把初版和改进版分别放进同一间小屋，均从玩家正在选伞的状态开始。320 句中新编中文和英文各 160 句，每档每句只测一次，三档合计仍只有 320 个不同输入。由同一个 AI 出题、独立于实现编写，已和前两批共 1,134 句去重，没有真人独立复标。训练另用 400 句。前一批 1,024 题已公开，本轮只用作回归，不能用旧题成绩替代这次的新题结果。

改进后答对 258 句，比初版多 46 句。其中改对 62 句、改错 16 句，两版都没答对的有 46 句。动作和目标均正确的有 120/160，撤销 53/64。123 个预览里有 3 次错误，两次把回忆当请求，一次改口后选错物体。每次判断后再推进三步，未观察到未经确认的执行。整体、动作和撤销都还没达到 90%、90%、98% 的目标。

三档逐句结果一致，均没有启动异步动作复核。因此表中的 P95 是本机无界面、上限 60 FPS 条件下的判断耗时，不代表生成速度。单独移除这个 19,979 字节的小模型后，离线成绩从 258 降到 257，主要提升来自解析和上下文判断。分类器在另两处留出场景里答对 73/80，测的是语气类别，不能当成行动正确率。

### Offline verification / 离线复核

Run from a source checkout or the extracted benchmark archive. The checks read the saved evidence without launching models. 在源码或解压后的测评包根目录运行即可，不需要模型权重。

```sh
python benchmarks/holdout07b/build.py --check
python benchmarks/refinement.py --check
python benchmarks/refinement_report.py --check
```
