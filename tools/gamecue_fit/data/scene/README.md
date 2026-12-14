# Scene training inputs · 场景判定训练集

This directory holds the small **Rain House teaching example**. To add a new room, action or object, start with `CommandLanguage` and `LiveCommands`. They take a live catalog. These two TSVs are only for developers changing the example's dialogue and intent policy.

这里是**小屋教学示例**的训练数据。给自己的游戏增加动作、房间或道具，可以先用 `CommandLanguage` 和 `LiveCommands`，在游戏运行时传入词表和可见物件。只有修改小屋这套对话与意图分类时才需要接触下列语料。

## Format · 格式

One UTF-8 line per example, label first, one literal tab, then text. No header. The 2,063 Chinese and 2,253 English lines were written with AI assistance. They are synthetic examples. There are no player logs, evaluation labels or engine IDs here. Keep new examples out of recorded test panels. Split by session, writer and world before training. Filter private identifiers before retaining material.

每行以一个实际制表符分隔标签和文本，UTF-8 编码，无表头。中文 2,063 条，英文 2,253 条，均为 AI 辅助编写的合成样本。文本最长 256 个 UTF-16 代码单元，重复、空白和非法字段会被检查。新增数据先去掉身份信息，按会话、作者和场景隔离训练与验收集。已用于调试的例句只做回归。

| Labels | Meaning | 含义 |
| --- | --- | --- |
| `red blue left right` | Named object or side of the room | 颜色或房间内的左右方向 |
| `actor_near actor_far player_near player_far` | Reference person and distance | 指定从谁出发、取近还是远 |
| `wood exit` | Request fire or a visit to the door | 请求生火或走到门口 |
| `cancel none clarify unknown` | Withdraw, no request, insufficient detail, unanswered question | 撤回、无请求、需澄清、未知问题 |
| `breakfast forecast joke hello` | Authored replies | 预写的早餐、天气、玩笑和问候 |

## Rebuild from the source root · 源码根目录复现

```sh
python -B tools/gamecue_fit/scene_intent.py --build
python -B tools/gamecue_fit/scene_intent.py --check
python -B tests/scene_intent.py
```

The builder estimates a 12-class decision and three binary projections from sparse features, averages 22 passes in a fixed seeded order, and rounds the weights to signed bytes. The generated C# and GDScript contain the same integer coefficients and policy. Run both host tests after changes. A trained head suggests a response. It cannot grant permissions, infer invisible objects or replace engine checks.

训练器从稀疏特征学习 12 类话语判定和三组辅助判断，分别估计参照人、远近、是否排除最后提到的颜色或方位。固定随机种子训练 22 轮，平均权重后量化为有符号字节。该过程只训练小型分类器，不改变 GGUF 基座。修改后需分别在 Godot 和 C# 端验证，尤其是改口、否定、换位与离场。权限、实体是否存在和效果是否发生仍由宿主判定。
