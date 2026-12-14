# 合成对话意图训练材料 / Synthetic dialogue intent training data

这些样本是独立原创的中英文合成训练文本，场景为玩家面对 NPC 提供的两件可借道具。仅用于训练意图分类器，不是测试集、评测题或实测对话；不含真实个人隐私。中英文分别创作，不要求逐句对应。

These independently authored Chinese and English examples train an intent classifier for a player responding while an NPC offers two borrowable items. They are synthetic training material, not tests, evaluation prompts, or recorded conversations. They contain no real personal information. The languages are authored separately rather than aligned translations.

每个文件无表头，每行 `tag<TAB>utterance`，UTF-8 编码。每种语言七个标签，每标签 42 句，共 294 句。标签含义 / Labels:

- `cancel`: 取消借用或拒绝协助、已找到所需物品 / cancel borrowing, decline help, or report that the needed item is now found.
- `report`: 叙述往事、听闻、转述或假设，不要求当前行动 / past experience, hearsay, quotation, or hypothetical without a present action request.
- `unclear`: 指代、需求或选择仍不明确 / unresolved reference, need, or choice.
- `aside`: 问候、闲聊或与当前道具选择无关的话题 / greeting, small talk, or an unrelated topic.
- `select`: 当前明确选择一个道具，包括排除、改口、位置和省力描述 / a definite present item choice, including elimination, correction, position, or effort-saving descriptions.
- `go`: 请求带路到门口、外面或离开当前地点 / request guidance to a door, outside, or away from the current place.
- `warm`: 请求生火、点炉、添燃料或开启暖气取暖 / request a warming fire, stove, fuel, or heating.

已用 Python 标准库检查标签白名单、每类数量、规范化后的全句重复及 TSV 字段格式。文本中的否定、引语和改口需结合整句话理解。

Checked with the Python standard library for allowed labels, class counts, normalized exact duplicates, and TSV field format. Interpret negation, quotation, and corrections using the whole utterance.
