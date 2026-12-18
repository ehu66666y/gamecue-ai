# Loading measurements · 加载期预热实测

Windows x64, .NET SDK 10.0.303, Unity 2022.3.62f2c1 bundled Mono and Godot 4.8 headless. 41 fresh processes, 32 public developer examples per run. All 32 matched every time, including identical routes, reasons, verbs, targets and preview flags across hosts.

仅测公开开发样例。每轮均为 32/32，三端的路线、原因、动词、目标和两项预览权限标志一致。第 11 句后中断预热和完整预热均保留了独立读取器的待确认预览。C# 另测了预先取消的后台任务。

### P95 per request · 单句 P95（ms）

| Host | Cold 冷启动 | SDK 原预热 | Step 分步 | Worker 后台 |
| --- | ---: | ---: | ---: | ---: |
| .NET 10 | 3.989 | 0.410 | 0.387 | 0.333 |
| Unity Mono | 4.756 | 0.626 | 0.688 | 0.577 |
| Godot | 0.910 | 0.658 | 0.615 | — |

### Loading cost · 加载代价（ms）

| Host / method | First cold 冷首句 | Preheat 预热 | First warm 热首句 | Setup + preheat + first 合计 |
| --- | ---: | ---: | ---: | ---: |
| .NET / Worker | 120.962 | 132.806 | 0.192 | 147.601 |
| Mono / Worker | 69.755 | 87.556 | 0.145 | 170.161 |
| Godot / Step | 0.787 | 5.644 | 0.369 | 40.830 |

Use the C# worker when loading must stay responsive. Dispatch took 0.931 / 1.845 ms. Peak synchronous slices took 123.922 / 75.191 ms. Wait for the worker before accepting input. Godot’s largest slice took 0.767 ms. One Godot run had a higher P95 after preheating.

预热将成本移入加载期。C# 优先选后台入口，提交后等待任务完成再开放输入。Godot 可选分步，收益有波动。三端未预热时的初始化加首句分别为 135.925、155.362、38.069 ms。初始化包含模型和场景配置。计时不含进程启动、画面呈现或帧间等待。未测 Unity 编辑器、IL2CPP 或实际帧率。

### Recompute · 复算

Use Python 3.10+ in this directory. Each column is a median of per-process values over four C# or three Godot runs per method, rotating launch order. 每轮按升序第 31 个值取 P95。合计先逐轮求和再取中位数。`steps` 首项为构造开销，其后 15 项为各句耗时。原始计时除以 `frequency` 再乘 1000 得毫秒。

```text
python verify.py --check results.json
```

This recomputes [the saved timings](results.json) without an engine. To rerun locally use `python verify.py` with the full100 SDK snapshot and the original public collection. 重新实测时使用独立临时副本，结果写入 `.artifacts/gc10-prelude/`。可用 `--editor` 和 `--engine` 指定本机工具路径。
