# Glasshouse

[中文玩法](#玻璃温室) · [Clue journal](../evidence/README.md) · [Perception](../../../docs/PERCEPTION.md)

**A small Godot teaching scene.** Mei and Jun have separate views of a fruit bench. A reed blind blocks Jun’s view. He can hear a rustle and receive a direction from Mei, but he needs to see the fruit before he can ask to pick it.

You control both requests. Watch the two sight lines and the moving basket. Try to stop it just before it reaches a fruit. The lesson uses local game logic, two simulated viewpoints and an in-memory checkpoint. It sends no command to physical equipment.

## Run

From the repository root, use an existing Python installation and the Godot 4.8 console executable. The first command stages an isolated project and checks its actual scene. Open that project to play.

```powershell
$engine = "C:\Godot\Godot_v4.8-stable_win64_console.exe"
python experiments/coop09/glasshouse_demo.py --engine $engine --check
& $engine --path .artifacts/coop09-glasshouse/project
```

To rerun just the scene checks in a staged copy, use `& $engine --headless --fixed-fps 60 --path .artifacts/coop09-glasshouse/project --script res://glasshouse/checks/run.gd`. Require exit 0, `GLASSHOUSE_OK`, zero stale writes and no script errors.

## Try three short experiments

1. **What did Jun learn?** Wait a few seconds and press **H**. His source changes from sound to Mei’s hint. The hint keeps the time of the original sighting. “East” refers to Mei’s station. Neither the sound nor the hint puts an item into Jun’s list of targets. Click the blind or press **B** to lift it.
2. **Who gets the fruit?** Press **V** to preview both requests, then **C** to confirm both displayed requests together. One basket moves. Press **Esc** before it arrives. Try **V**, **C** again on that same fruit. With equal priority the next turn starts after the last winner. Let the basket finish and check that the picked count rises by one.
3. **Can an old approval survive?** Restart with **R**, lift the blind, preview and confirm. Click the other fruit or press **T** while the basket moves. Try withdrawing access with **P** on another trip. Finally save with **S** during approach and load with **L**. Check that no basket resumes. A new request needs a new preview and confirmation.

All actions have on-screen controls. **Z** switches between English and Chinese. **M** enables the optional chime, which starts muted. The initial scene provides a checkpoint until your first save. Each save replaces it. Restarting or closing the scene discards it.

## How the scene stays honest

- [lesson.gd](lesson.gd) samples the two fixed eye positions. A real `StaticBody2D` on collision layer 6 (mask 32) follows the illustrated blind. A sight ray must reach the selected fruit. After a blind movement the host waits for physics to see the last transform. A movable basket keeps the observation points fixed.
- The scheduler allows two unit-cost looks per step. The host refreshes both views every 60 physics ticks and on preview, confirmation and settlement. At the default 60 Hz, clues last 30 seconds, a preview remains usable for just under 56 seconds and the basket takes four seconds. The two badges show the age of the current direct observation or the original clue.
- Each steward receives only their own permitted, unobstructed rows. The pair needs two independent previews. Confirmation submits equal-priority offers for the same fruit in one step. The host rechecks the winning receipt, access, object generation, clear sight and basket arrival before changing one fruit bit. Stops and room changes run before settlement.
- The in-memory snapshot holds a tick, the two committed fruit bits, the blind position and two versioned journals. Loading creates a fresh room and session. The current access policy stays with the host. No selected target, preview, queued request, approval, basket trip or claim is saved.
- [The headless check](checks/run.gd) presses real controls through the viewport. It also adds an independent obstruction between preview and confirmation and again during travel. The two scenery scripts and [rig.gd](rig.gd) only illustrate the lesson. No model, external art or network connection is required.

## 玻璃温室

这是一个双人协作教学场景。用上面的命令运行。小梅能看见两枚果实，阿钧面前有遮帘，只听得见沙沙声。两位看护各自观察，玩家决定是否确认两人的申请。

1. 等几秒后按 **H** 传话。阿钧获得的是小梅目击时的方位和时间，“东边”以小梅的观察位为准。点击遮帘或按 **B** 升起，等阿钧看清果实。
2. 按 **V** 预览，按 **C** 同时确认两人申请。只有一个吊篮出发。抵达前按 **Esc** 叫停，再试同一枚果实，可以看到同等优先级下的轮换。让吊篮走完全程，收获只增加一枚。
3. 在途中点击另一枚果实或按 **T** 换目标，按 **P** 收回或重新允许采摘。换目标和撤权都会清除旧确认。按 **S** 存档、**L** 读档，吊篮不会自动续跑。

存档仅保留当前模拟步、已采果实、遮帘位置和两人的线索。读档沿用当前权限，采摘必须重新确认。**R** 重开，**Z** 切换语言，**M** 开关提示音。重开或退出后，临时存档会清空。整个示例只在游戏内运行。
