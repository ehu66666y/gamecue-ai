# Perception regression tests · 感知回归测试

[Integration](../../docs/PERCEPTION.md) · [接入说明](../../docs/PERCEPTION.zh-CN.md)

Run from the repository root. Each command exercises hand-authored fixtures without models or network services. Use the local Godot 4.8 console binary and the path to your own Unity 2022.3 Windows installation.

在仓库根目录执行。每组测试独立运行，使用手写场景，无需模型或网络服务。把 Godot 4.8 控制台程序和 Unity 2022.3 Windows 安装位置换成本机路径。

```powershell
dotnet restore tests/perception/Perception.Tests.csproj --configfile NuGet.Config
dotnet run --project tests/perception/Perception.Tests.csproj --configuration Release --no-restore

& "C:\Godot\Godot_v4.8-stable_win64_console.exe" --headless --path godot --script res://tests/perception.gd

python -B tests/perception/mono.py --editor "C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe"
```

Require successful exit, a final `PERCEPTION_OK` and no script errors. Compare `PERCEPTION_TRACE` across the three runs. Each row in that line represents one sample in the order `next/reason/direction/confidence/age/item-count`. All 13 rows must match. The programs also assert each row independently.

检查程序正常退出、出现 `PERCEPTION_OK` 且没有脚本报错。三次 `PERCEPTION_TRACE` 应逐项相同。每条记录依次列出建议、原因、方向、强度、经过的模拟步和候选数，共 13 条。程序也会逐条核对预期结果。

- Godot checks actual 2D physics, visibility, node reuse and the interaction ledger. C# drives Grounded through confirmation and settlement. The Mono runner uses the installed Roslyn compiler and managed runtime. It compiles the Unity sensor without starting the editor. It cannot verify Unity physics, Play Mode or IL2CPP.
- Godot 覆盖二维物理遮挡、显隐、节点复用和交互记录。C# 走通 Grounded 的确认与结算。Mono 脚本用已安装的编译器和托管运行时，编译传感器时不启动编辑器。它没有验证 Unity 物理、Play Mode 或 IL2CPP。
- `PERCEPTION_BUDGET` reports kernel P95 in microseconds after 50 warmups and 500 timed calls with 128 sightings, 32 anonymous cues and 32 memory slots. The inputs are prepared before timing. The measurement excludes physics, UI, language processing and model work. Timings vary by machine.
- `PERCEPTION_BUDGET` 先预热 50 次，再测 500 次核心采样，单位为微秒。每批预先准备 128 次目视和 32 条匿名线索，记忆容量为 32 条。耗时不含物理、界面、语言处理或模型，结果随机器变化。
