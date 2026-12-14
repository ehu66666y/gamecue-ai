# Turn intent · 单句意图分类

[English](#english) · [简体中文](#简体中文) · [CSV](../examples/turns/intent.csv) · [Python](../tools/gamecue_fit/turn_model.py) · [Godot](../godot/addons/gamecue_ai/turn_model.gd)

## English

“I asked for a lantern yesterday” and “Pass the lantern down to me” mention the same object. This optional text classifier estimates what the speaker is doing with the sentence. It has no access to the scene, earlier turns or permissions. Keep explicit stops, live object checks and confirmation in the game. A `request` by itself grants no action.

Load [the profile](../godot/data/turn_model.json) once. Include the JSON in Godot exports. Missing or invalid profiles, unsupported input and zero feature matches return `{}`. The top softmax `score` and the gap to the runner-up (`margin`) measure relative support. Neither is calibrated for your players.

```gdscript
var tagger := preload("res://addons/gamecue_ai/turn_model.gd").new()

func _ready() -> void:
    if tagger.load_profile("res://data/turn_model.json"):
        print(tagger.predict("Yesterday I asked for the white paper."))
```

### Evidence

The [training script](../tools/gamecue_fit/turn_model.py) uses normalized binary features from Han characters, ASCII words, question and exclamation marks, adjacent pairs and word boundaries. It fits a linear softmax classifier with full-batch cross-entropy and L2 regularization. A single scale maps signed int8 weights back to logits. The shipped JSON contains **767 features in 19,979 bytes**.

All 400 examples are authored teaching lines, evenly split between Chinese and English. Eight scenes supply 320 training rows. Only training rows select features, fit weights and set the quantization scale. Lighthouse and tailor scenes supply 80 validation lines. The int8 export classified **73/80** correctly (Chinese 36/40, English 37/40). This small validation set shares writing conventions with training. It cannot establish live player accuracy.

| Expected / 预期 ↓ · Predicted / 预测 → | request 取物 | history 叙述 | cancel 撤销 | clarify 待澄清 | aside 闲聊 |
| --- | ---: | ---: | ---: | ---: | ---: |
| request | 13 | 1 | 0 | 0 | 2 |
| history | 0 | 15 | 0 | 1 | 0 |
| cancel | 0 | 1 | 15 | 0 | 0 |
| clarify | 0 | 0 | 0 | 16 | 0 |
| aside | 2 | 0 | 0 | 0 | 14 |

Two of 64 non-requests were mistaken for requests. One of 16 cancellations was classified as history. All 80 had a prediction. The table measures text labels only. A rejected proposal or an actual transfer needs separate host tests.

### Reproduce or retrain

Run from the checkout root with Python 3.11+. The final command optionally checks Python and Godot 4.8 predictions in an isolated project. Set `$engine` to the local console executable in PowerShell.

```powershell
python tools/gamecue_fit/turn_model.py --check
python tests/turn_model.py
python tests/turn_model.py --engine $engine
```

Copy the CSV, retain the header `split,scene,language,label,text`, and write new lines with `zh` or `en`. Use one scene ID per role or object group. Assign each group entirely to `train` or `validation`, with all five labels in each split. Use a new output file. Review errors before copying the resulting JSON into your project.

```powershell
python tools/gamecue_fit/turn_model.py --csv my-lines.csv --out my-turns.json
python tools/gamecue_fit/turn_model.py --csv my-lines.csv --out my-turns.json --check
```

## 简体中文

“我昨天找你要过提灯”和“把提灯递过来”都提到了提灯。前一句在讲过去的事，后一句才是在要东西。上面的 Godot 示例只判断这一句话的用途。模型看不到场景、前文或权限，不能直接选目标或执行操作。游戏仍须优先响应停手指令、核对当前物体并等待玩家确认。

启动时加载一次 JSON，导出游戏时记得包含该文件。模型缺失、格式错误、输入无效或没有匹配的特征时返回 `{}`。返回值中的 `label` 是首选类别，`score` 是最高 softmax 分数，`margin` 是前两名的分差。分数不能直接当成对真实玩家的正确率。

训练器把汉字、英文单词、问号、感叹号、相邻组合和句子边界编码成稀疏特征。归一化后，以带 L2 正则的线性 softmax 分类器拟合，再把权重量化为 int8。默认模型有 767 项特征，JSON 共 19,979 字节。

400 句教学样例中英文各半。八个场景的 320 句用于选词、拟合和确定量化比例。灯塔与裁缝铺的 80 句仅用于验证，量化后答对 **73/80**，中文 36/40，英文 37/40。上表每行是预期类别，每列是预测类别。64 句非取物请求中有 2 句闲聊被判成取物，16 句撤销中有 1 句被判成历史叙述，例如“撤销刚才的缎带订单”。这批样例与训练样例的写法相近，不能据此推算实机误执行率。

在仓库根目录运行上方命令即可离线复算。自训时复制 CSV，保留表头和五类标签，语言填 `zh` 或 `en`。按角色或物品分组，每组只进入 `train` 或 `validation` 中的一边，两边均需覆盖五类。输出路径须是新文件。`--check` 重新计算并逐字节对照现有模型，核对无误后再将 JSON 接入自己的工程。
