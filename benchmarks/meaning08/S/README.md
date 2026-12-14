# Semantic Transfer S · 独立合成双语评测

## 中文

本组由独立 AI 创作并标注，全部是合成数据。六处虚构游戏场景共含 24 个物件，三处用于拿取，三处用于检查。192 句模拟玩家表达中，中文和英文各 96 句，按各自语言分别创作，没有逐句翻译关系。这里没有真人玩家记录。

作者只参考了 R 的校验规则和 15,016 条旧文本的哈希，未接触引擎、SDK、旧样本文本、旧答案或模型预测。作者先写下 `worlds.json` 并登记 `inventory.sha256`，随后编写语句和预期结果。所有请求仅指虚构场景内的操作。

- 场景标签给出格位。原点在左上角，X 向右，Y 向下。单行场景从左至右依次排列，其余场景按两行两列解读。西北对应左上角。
- 每句独立判断。盲测时仅使用 `worlds.json` 和 `masked.json`。后者的每行依次给出场景编号、语言和原话。行序由这三个字段的哈希决定。
- 先固定预测，再打开 `cases.json`。同序各行在原有三列后附加预期路由、目标编号和分组。只有 `preview` 行填写目标编号。
- 在本目录运行 `python -I -B build.py --check`，可只读核对 `lock.json`、同目录的六个文件及 `../past.sha256`。去重时先做 NFKC 和大小写折叠，只保留字母数字字符，再对 UTF-8 字节计算 SHA-256。

校验能确认文件完整性、配额、字面重合限制和指纹去重。语义标注来自创作者的判断，未做真人独立复核。

## English

An independent AI author composed and labeled this synthetic panel. Six fictional game scenes contain 24 objects. Three scenes support bringing objects and three support inspecting them. The author wrote 96 Chinese and 96 English player lines separately, without pairing them as translations. All 192 lines simulate player speech. No player logs were collected.

The author consulted only the R validation rules and 15,016 earlier text hashes. The author had no access to the engine, SDK, earlier examples or answer keys, or model predictions. The digest of `worlds.json` was recorded in `inventory.sha256` before any utterances or expected outcomes were written. Every action refers to a virtual scene.

- Read the cell positions from the labels. The origin is at the top left, with X increasing to the right and Y increasing downward. Read single rows from left to right. Other scenes use a two-by-two grid with northwest at the top left.
- Treat each row independently. For blind evaluation, use only `worlds.json` and `masked.json`. A masked row contains the world ID, language and utterance. A hash of those three fields determines row order.
- Freeze predictions before opening `cases.json`. In matching row order it adds the expected route, target ID and group. Only `preview` rows have a target ID.
- Run `python -I -B build.py --check` here for read-only verification against `lock.json`, the six local files it covers and `../past.sha256`. Fingerprints use NFKC, case folding, retention of alphanumeric characters and SHA-256 over UTF-8 bytes.

The validator checks integrity, quotas, literal overlap limits and fingerprint uniqueness. The author reviewed the semantic labels. They have no independent human adjudication.
