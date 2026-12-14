# Cooperation simulations · 0.9 / 协作仿真复核

Run [check.py](check.py) from the repository root with Python 3.11+ and the .NET 10 SDK. The first command is the baseline. The second adds installed engines. Either engine flag also works alone.

在仓库根目录使用 Python 3.11 以上版本和 .NET 10 SDK。第一条命令运行基础检查。第二条加入已安装的引擎，也可只提供其中一个路径。

```powershell
python -I -B -S experiments/coop09/check.py

$engine = "C:\Godot\Godot_v4.8-stable_win64_console.exe"
$editor = "C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe"
python -I -B -S experiments/coop09/check.py --engine $engine --editor $editor
```

| Selection | Checks run | 检查范围 |
| --- | --- | --- |
| .NET | [Claims](claims/README.md), [journal](evidence/README.md), [crowd](crowd/README.md) and [archive](replay.py) | 默认核验 27,465 次占用表操作、74 个房间用例、线索存档、货单与档案 |
| Python | Offline [budget](budget/study/README.md) and [burst](budget/bursts/README.md) replays, audit tests and chart | 默认离线复核两份已保存的预算记录、反例和图表 |
| `--engine` | Headless Godot 4.8 paired claims, 204-byte .NET → Godot → .NET checkpoint, archive, budget and burst tests, [3D visibility](visibility/README.md) | 增加无窗口双端占用检查、存档互读、档案、预算与突发调度、[三维视线及五项故障对照](visibility/README.zh-CN.md) |
| `--editor` | Unity 2022.3 for Windows, compiler and Mono only. No Play Mode or IL2CPP. | 使用 Unity 自带编译器和 Mono 复核货单与档案，不启动编辑器 |

Require exit 0 and a final `COOP09_OK` line. A full run ends with `dotnet=pass godot=pass unity-mono=pass`. Omitted paths produce explicit skips. A requested host that fails, omits its marker or produces a mismatched record fails the command.

退出码为 0 且末行出现 `COOP09_OK` 才算通过。完整复核应显示三项 `pass`。没有提供路径的项目会标为 `skip`。已指定的运行环境若失败、缺失成功标记或输出不一致，整条命令失败。

The runner compares all 192 exported archive schedules per selected host. It checks the fresh `.artifacts/coop09-visibility/summary.json` against the [saved counts and trace digests](visibility/summary.json) for 8, 64 and 256 observers. It never refreshes the saved timing studies. The simulations use scripted input and game state. They do not measure rendering, live player behavior or physical equipment.

每个运行环境导出的 192 条档案记录都要核对。三维检查将新结果与仓库中 8、64、256 人三组的计数及轨迹摘要逐项比较。两份历史计时记录只读。这里验证脚本输入下的游戏逻辑，不测渲染、真人行为或现实设备。
