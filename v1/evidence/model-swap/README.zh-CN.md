# M1 · 换模型时哪些工作可以省掉

[English](README.md) · [逐次记录](m1/work.tsv) · [耗时](m1/times.tsv) · [输入和程序摘要](m1/study.json)

把四份锁定的 F16 文件放进两个空目录。先取 BGE 中文、BGE 英文和 Nomic，随后把同一份配方应用到独立的 Qwen3。两组各执行 13 条命令。每份都自动选择 Q8_0，给 `yard.gate` 训练一个任务头。没有更新基础模型的权重。

| 单个编码器发生的变化 | 新编码 | 复用 | 重新拟合任务头 | 校准 | 复跑验证 |
|---|---:|---:|:---:|:---:|:---:|
| 首次放入模型 | 20 | 0 | 是 | 是 | 是 |
| 从缓存启用 | 0 | 20 | 否 | 否 | 是 |
| 只改文件名再启用 | 0 | 20 | 否 | 否 | 是 |
| 只改一句验证文本 | 1 | 19 | 否 | 否 | 是 |
| 只改一句校准文本 | 1 | 19 | 否 | 是 | 是 |
| 只改一句训练文本 | 1 | 19 | 是 | 是 | 是 |

每次改文案都从原配方开始，只写缓存。最后重验，当前启用的部署摘要保持不变。只读计划不提前承诺未知量化结果。模型改名依靠文件内容识别，不能跳过校验。四份文件走过同样的步骤，结论只覆盖这次的 GGUF 编码器、配方和运行库。

| 编码器 | 向量维度 | 初次验证 | 错误激活动作 |
|---|---:|---:|---:|
| BGE Small 中文 v1.5 | 512 | 6/6 | 0 |
| BGE Small 英文 v1.5 | 384 | 5/6 | 0 |
| Nomic Embed Text v1.5 | 768 | 5/6 | 0 |
| Qwen3 Embedding 0.6B | 1024 | 6/6 | 0 |

英文 BGE 和 Nomic 各有一条中文判断错误。四份模型反复做的是同一组 3 条英文与 3 条中文验证题，不能把这些结果相加来估计新玩家的正确率。`ready` 只说明技术上可以加载。请用自己游戏里的未见对话再验收。

Windows CPU 每次使用两个推理线程。三份研发模型一起首次构建用了 13.52 秒，单独的 Qwen3 用了 23.57 秒。改名后重新核对并启用分别用了 3.23 秒、8.85 秒。计时从启动命令到进程退出，包含文件读取、摘要比对和离线验证，只有一次观察。这些秒数不代表玩家等待时间。

## 复核与重做

第一条命令只用 Python 3.11+。它检查 26 个回执、分组输入、依赖变更、激活边界和表格。后两条命令从头实测，需兼容的 Windows 原生运行库和[指定摘要](../../real_models.py)的四份本地权重。输出和暂存路径都用空闲的新目录。将开发包、工具目录和原始权重目录分别传给 `$developer`、`$tools` 与 `$models`。

```powershell
python -ISB -X utf8 v1/adaptation/audit.py --study v1/evidence/model-swap/m1 --pin 67ca9810d19714e32d3b46394155e13530a2020daf788cb37996bcc626504f8d
python -ISB -X utf8 v1/real_models.py --developer $developer --tools $tools --models $models --scratch .artifacts/models-work --out .artifacts/models-report
python -ISB -X utf8 v1/adaptation/audit.py --study .artifacts/models-report --record
```

原始开发包来自本地提交 `75c71bd`，清单 SHA-256 为 `c3bf0ad1c4782e9e2178e45d44e1ac224e42452b4d6e40fafa7b8e968a5a39b4`。换版本或机器应单独保存记录。重做时比较实际工作量、激活摘要和验证结果，耗时不要求相同。
