# Transfer 0.7

## 中文

这是一套为 0.7 版编写的离线迁移测试。四组虚构环境由独立的 AI 作者设计。作者只接收数据格式、交互语义和配额，没有查阅被测实现、项目资料、既有测试集或测评结果，也没有联网取材。

先定义动作、可选对象、可用组合、双语名称和相对位置，将 `worlds.json` 落盘并记录 SHA-256。随后分别用中文和英文编写对话，各 128 条。两种语言没有逐句对译。编写对话后未回填别名。所有对话均为 AI 创作，没有采集真实玩家发言。

### 运行边界

每行都是独立场景。运行时仅提供对应环境、语言、原话和当前提议。若提议非空，表示同伴刚刚提出对所有符合条件的对象执行该动作，玩家尚未选定对象。每行开始时清空前一行状态。位置比较只考虑允许该动作的候选对象。横向坐标由小到大表示从左到右，两种距离分别以同伴和玩家为参照。

`cases.json` 的字段依次为环境标识、语言、原话、当前提议、期望路由、期望动作、期望对象、分组。后四项只供测评使用。只有 `preview` 带有期望动作和对象。预览不授权实际执行。请勿将答案、分组、文件顺序或其他行传给被测程序。

### 适用范围

每组环境的每种语言都有 32 条，配额见下表。相同环境下的样本共享名称和交互规则。均衡配额无法反映玩家真实使用频率，也不能据此推断开放式语音、多轮对话或实机执行的可靠性。开发者看过内容或按结果调过系统后，应将后续复测记为回归测试，另取未见样本衡量盲测表现。

## English

An independent AI author designed four fictional settings for this offline transfer test of version 0.7. The author received the format, interaction rules and quotas. The author did not consult the implementation, project materials, prior test sets, evaluation results or the web.

The author defined actions, objects, eligibility, bilingual names and positions first, wrote `worlds.json` and recorded its SHA-256 before composing any utterance. The 128 Chinese and 128 English lines were written separately, without line-by-line translation. No aliases were added afterward. All dialogue is synthetic and AI-written. None came from player recordings.

### Evaluation boundary

Reset all state for each row. Supply only the relevant setting, language, utterance and current offer. A nonempty offer means the companion has just proposed that action on any eligible object, with no object selected yet. Compare positions within the eligible set. Horizontal values increase from left to right. The two distance fields refer to the companion and the player respectively.

Each row in `cases.json` contains the setting ID, language, utterance, current offer, expected route, expected action, expected target and group, in that order. Reserve the last four fields for evaluation. Only `preview` has an expected action and target. A preview grants no permission to execute. Keep answers, group membership, row order and other rows out of the system under test.

### Scope

There are 32 rows per setting and language, with the quotas below. Rows in a setting share vocabulary and interaction rules. Balanced quotas cannot estimate real player frequencies or establish reliability in open-ended speech, longer conversations or live execution. Once developers inspect the data or tune against results, count subsequent runs as regression checks. Use fresh unseen material for another blind evaluation.

## 每组环境、每种语言的配额 / Quotas per setting and language

| 分组 / Group | 总数 / Rows | 含提议 / With offer |
| --- | ---: | ---: |
| named | 8 | 0 |
| offered | 3 | 3 |
| spatial | 4 | 2 |
| repair | 3 | 2 |
| cancel | 4 | 4 |
| report | 4 | 2 |
| ambiguous | 3 | 2 |
| aside | 3 | 1 |
| 合计 / Total | 32 | 16 |

## 离线校验 / Offline verification

在本目录运行以下命令。只使用 Python 3 标准库。所有文件使用 UTF-8、无 BOM、LF 换行。校验器按原始字节比对摘要，检查结构、对象与动作组合、配额和去重。查重时先做 NFKC 规范化和大小写折叠，仅保留字母与数字。校验器只读，不计分，也不判断每句话的语义标注是否正确。摘要可用于比对已知版本。独立核验来源时还需保留一份外部可信摘要。

Run the command below from this directory using the Python 3 standard library. Preserve UTF-8 without BOM and LF line endings. The read-only audit checks byte hashes, structure, action eligibility, quotas and duplicates. Duplicate detection applies NFKC and case folding, then keeps only letters and numbers. The audit does not score an engine or establish the semantic correctness of annotations. Keep a trusted digest separately if you need independent provenance.

```text
python -I -B build.py --check
```
