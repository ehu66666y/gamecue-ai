# Stop before a story trigger / 剧情区前的导航预停

The optional [Godot 4.8 adapter](../godot/addons/gamecue_ai/nav_approach_3d.gd) follows a 3D navigation path up to a preview. Use one instance for a body while the game has opted into reversible travel. The host owns cancellation, confirmation, gameplay effects and the next movement controller.

角色先沿可走路径靠近，在第一个剧情触发区前停下。没有触发区时也在终点前停步。角色的实际胶囊已经计入扫掠，额外距离沿折线预留。斜向接近时，与触发区表面的垂直距离会稍小。需要固定垂直净空时，请扩大专用预警体积。

## Scene setup / 场景约定

- Put a single upright, unscaled `CapsuleShape3D` on a `CharacterBody3D`. Use a foot origin and center the capsule at half its height. Place the destination marker on the same world navigation map. Bake the mesh for the body's radius and clearance. The adapter expects the feet and marker within 1 mm of the returned endpoints.
- Use a dedicated physics layer for volumetric `Area3D` story triggers or static trigger bodies. A mask value of 4 selects layer 3. The body's ordinary collision mask should cover floors and solid walls. Navigation layers are independent. The adapter probes the whole route each tick, up to 64 path points and 16 simultaneous contact shapes. Profile the cost before enabling it for crowds.
- Wait for navigation and physics synchronization. A nonzero [map iteration](https://docs.godotengine.org/en/stable/classes/class_navigationserver3d.html#class-navigationserver3d-method-map-get-iteration-id) can refer to an older map. Check that the intended region is available. [Motion casts](https://docs.godotengine.org/en/stable/classes/class_physicsdirectspacestate3d.html#class-physicsdirectspacestate3d-method-cast-motion) skip initial overlaps, so the adapter tests overlaps separately.

## Integration / 接入

Call both methods from the physics loop. Use simulation milliseconds, a strictly increasing host revision per attempt, a margin greater than 1 mm, and a distance budget in world units. The following functions belong to a script on the body.

```gdscript
extends CharacterBody3D

var travel := preload("res://addons/gamecue_ai/nav_approach_3d.gd").new()

func start_preview(goal: Node3D, revision: int, sim_ms: int, opted_in: bool) -> bool:
    return travel.begin(self, goal, revision, sim_ms, 4, 0.25, opted_in, 450, 1)

func step_preview(revision: int, sim_ms: int, delta: float, clear_to_move: bool) -> float:
    return travel.advance(revision, sim_ms, 2.5 * delta, clear_to_move)
```

处理手动输入、暂停、切场景、权限或对象代次变化后，再决定本帧是否允许移动。传入 `false` 或调用 `cancel()` 可立即作废计划。世界变化尚未同步时由宿主先取消。每个物理帧调用一次，同一角色只保留一个运动控制器。每步最多走到下一个拐点，多余距离丢弃。

`state` runs from `signal` through `walking` to `boundary`. A change to the target, actor position, capsule, synchronized map or first contact cancels the attempt. A new trigger behind the actor on the original path can also cancel it. Solid obstruction is tested before committing a step. Inspect `reason` on cancellation. Partial paths, navigation links and uncertain contacts require a fresh host decision. Replan with a higher revision. No crossing or interaction is dispatched at the boundary.

## Reproduce / 复测

```powershell
& $env:GODOT_CONSOLE --headless --path godot --script res://tests/nav_approach_3d.gd
```

The [headless test](../godot/tests/nav_approach_3d.gd) builds its own L-shaped mesh, floor, movable areas, solid wall and link. It changes a corner at runtime and checks the replacement path, trigger replacement at identical coordinates, overlap, explicit interruption and stopping distance. Godot 4.8 on Windows passed 57 checks using each of GodotPhysics3D and Jolt Physics. The test uses level walkable surfaces. Steps, steep slopes, moving platforms, multi-shape rigs and host-specific quest logic need separate validation.
