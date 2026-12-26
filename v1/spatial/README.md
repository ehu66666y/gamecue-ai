# Spatial references

The host supplies one shared horizontal axis. Use negative coordinates for the left side of the room, zero for the center and positive coordinates for the right. If the scene uses a different origin, convert the measurements before passing them to the reader. A player-specific heading cannot be inferred from distance alone.

The literal reader checks the selected side before issuing its first receipt. The dialogue reader also checks an independently recovered preview against the alias-masked request. A directional phrase such as “the trike to my left” requires a matching side. Ordinals and comparative phrases such as “the third mic from the left” or “the leftmost lantern” rank the available observations independently of the origin. Disabling an operation on the winner cannot redirect the action to the runner-up. Tied candidates do not inherit the permission of the first array element.

Run the regression from the repository root with Python 3.11+ and .NET 10. Supply an unmodified 0.9.7 DevKit for the verified consumer. The default run applies the spatial changes in memory.

~~~powershell
python -I -B -S -X utf8 v1/spatial/test_spatial.py --kit $releasedKit
python -I -B -S -X utf8 v1/spatial/test_spatial.py --kit $releasedKit --candidate $builtKit --engine $godotConsole --editor $unityEditor
~~~

The second command loads the locally built runtime and compares all non-timing fields on .NET, Godot 4.8 and Unity 2022.3's bundled Mono outside the editor. With `--baseline` the same assertions run against 0.9.7 and should expose the original failures.

The cases reuse published speech from the 3A–P development panels and release checks. Object removal preserves the public noun list. Translation preserves relative positions. Rotations preserve identities, locations and permissions. The simulated hosts exercise both passive and approve-all schedules. Treat these as correlated regression checks.

## 中文说明

宿主提供房间共用的横轴，负值表示左侧，零表示中线，正值表示右侧。使用其他坐标原点的场景应先换算。仅靠距离无法推断玩家的朝向。

“左边那块鼓垫”要求目标确实位于左侧。“最左边那把”和“从左数第三个”按场景内相对位置排序。权限不足时，读者不会改选下一件物品。候选并列时，列表中首件物品的权限不能决定整组结论。

上面的命令使用 0.9.7 已校验的探针，默认只在内存中应用空间修复。传入完整候选包后可核对集成效果。相同原句在多种位置、排列、宿主和确认流程下重复测试，结果只用于开发回归。
