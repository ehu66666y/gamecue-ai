# Scene checks · 场景检查

From the built `DevKit` directory, use Python 3.11+ to check the lesson or a copy of your scene. The standalone script reads only the specified JSON data. It needs no game host or model.

在构建好的 `DevKit` 目录中，用 Python 3.11 或更高版本检查教学示例或自己的场景副本。脚本只读取指定的 JSON 数据，无需引擎或模型。

```sh
python -I -B -S validate.py
python -I -B -S validate.py --scene mine.json --json
```

Exit code 0 means the scene passed the replay input checks. Code 1 means the file could not be read or validated. Use `worlds` and `cases` as in `lesson.json`. Fix duplicate JSON keys. The script prints counts or a diagnostic without dialogue. Host-specific constraints and predictions still need a replay.

退出码 0 表示通过回放输入检查，1 表示读取或校验失败。按 `lesson.json` 的格式提供 `worlds` 和 `cases`，避免重复的 JSON 键。输出仅含计数或错误提示，不含对话。引擎特有的限制和实际预测仍需回放验证。

`world.id="rally" item.id="river"` with 17 entries and `names[16]` repeating `label` means the seventeenth alias duplicates the display name. Remove that entry in your copy. The limit is 16 per item, excluding the separate label. The checker never truncates or edits a file.

若 `world.id="rally" item.id="river"` 有 17 个别名，且提示 `names[16]` 重复了 `label`，请在副本里删去第 17 项。每件物品最多 16 个别名，显示名单独计算。工具不会截断列表或改写文件。

Run the regression tests from the repository root. 在仓库根目录运行回归测试。

```sh
python -I -B -S -X utf8 v1/preflight/test_preflight.py
```
