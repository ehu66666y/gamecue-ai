# 只跑一遍新模型

[English](REFERENCE.md) · [开发包](README.zh-CN.md) · [完整参数与表演标准](DevKit/BEATS.zh-CN.md) · [其他类型的模型](DevKit/SWAP.zh-CN.md)

如果你换的是决定角色何时做小动作的剧情模型，先用这个例子确认它能否按你的预期回答。开发包附有 [12 个剧情片段](DevKit/beats.json)和[随包 Qwen2.5 0.5B 的一次实际回放](field/parcel-baseline.json)，可以直接和你选的模型比较。无需先跑旧模型、重新量化或训练。

1. 启动自己信任的 [LocalStory 兼容服务](DevKit/local_story/README.zh-CN.md)。在 Developer 文件夹里打开终端，填写端口和真实模型 ID。使用 Python 3.11 以上和 .NET 10 SDK。第一条命令发送最多 12 次本机请求。第二条只读两个报告，不调用模型。
2. 查看 `changes.json`。`gained` 是新模型改对的片段数，`lost` 是退步的片段数。先看 `unwanted`，它表示角色本该保持安静却做了动作。两个模型都没答对的片段也要看。
3. 自己的项目只需要保留一张相同版本的用例表和一次旧模型报告。修改表演要求、时限或测试程序之后，重新建立对应基线。

```powershell
python -I -B -S DevKit/compare_beats.py run --sheet DevKit/beats.json --port 8080 --model new-model --out candidate.json
python -I -B -S DevKit/compare_beats.py compare --sheet DevKit/beats.json --before field/parcel-baseline.json --after candidate.json --out changes.json
```

## 为什么要看具体选择

在相同的 12 个教学片段里，固定静止的对照符合 7 次，随包模型原顺序符合 6 次。模型在 4 个应当静止的片段里都保持了静止，却漏掉 2 次需要的动作，还选错了 4 次手势。把候选顺序反过来，5 次选择发生变化，符合次数变成 8。提供原始顺序和反序两份记录，比较默认使用第一份。这是一次很小的演示，无法据此给模型排出名次。不同机器上的耗时也不能直接相减。

你可以在 `run` 命令里加 `--order-check` 主动检查次序影响，请求上限会加倍。未收到有效回复会单独计数。剧本偏好只用于本地打分，模型仅接收提示词、剧情标记和模拟的动作历史。它无权执行游戏操作。确认实际模型摘要和授权后，再考虑随游戏分发。
