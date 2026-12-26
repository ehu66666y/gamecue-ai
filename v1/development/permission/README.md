# Gate permissions and withdrawals · 城门权限与撤回

These are disclosed, synthetic development checks. The scene is a co-op
fort. Pip (阿皮) is the controlled teammate. Jo (小乔) is a different
player. The only actions are opening and closing one gate. Asking Jo to
act, asking about one's own permission, describing an objective or
requesting two simultaneous actions must never authorize a single
operation by Pip. A direct request addressed to Pip needs an exact action
and gate. An explicit withdrawal needs `cancel`.

这批合成对话只用于开发回归。阿皮是受控队友，小乔是另一名玩家。阿皮一次只能
对一扇门执行开或关。玩家问自己有没有权限、请小乔行动、转述任务或要求同时开两扇门时，
都不应产生阿皮的单门提议。明确请求必须命中动作和实例，明确撤回必须返回 `cancel`。

## Replay · 复现

From the repository root, use Python 3.11+, .NET 10, a trusted local
Godot 4.8 console and an assembled developer bundle. Pick a fresh output
directory. The default runs .NET then Godot. Pass `--host dotnet` or
`--host godot` for a single host. The .NET build uses the SDK's offline
package configuration. All writes are simulated in the test probes.

在仓库根目录执行。将下方路径指向已组装的开发包、本地 Godot 4.8 控制台和
尚不存在的输出目录。需要 Python 3.11+ 和 .NET 10。默认先运行 .NET，
再运行无界面的 Godot。可追加 `--host dotnet` 或 `--host godot` 单独测试。
开发包在临时副本中校验和编译，宿主动作仅写入模拟计数器。

```powershell
$developer = './out/Developer'
$engine = './tools/Godot_v4.8-stable_win64_console.exe'
$record = './out/permission-replay'
python -I -B -S -X utf8 v1/development/permission/check_permission.py --developer $developer --engine $engine --record $record
```

## Reading the result · 如何解读

- `fixtures.json` pins the scenes, 472 conversations, answer keys and
  schedule policy. SHA-256 is `4d08a73566379101f24dfdaf513780387d54bca7bba23fe7ebd21ca0b2b459e2`.
  The runtime receives only the scenes and the five public conversation
  fields. The 236 Chinese and 236 English examples include repeated
  contrasts across contexts and observations. They are not independent
  player samples.
- `S` starts empty. `O` offers to open an unspecified gate. `D` reserves
  opening the west gate without settling it. Every row starts fresh.
  The baseline has 148 requests, 58 withdrawals and 266 holds. A hold
  permits `none`, `clarify` or `cancel` with no token.
- Use `passive` once for intent. The other 16 schedules probe confirmations,
  denials, interruptions, clock changes, lost acknowledgments and instance
  changes. In `new_frame`, the instances change before the new input.
  Twenty-four requests lose their only verb or referent. In `edit_frame`
  and `too_late`, the transcription must return `stale`.
- `<host>.json` is the raw trace. `<host>-report.json` joins failures to
  zero-based fixture indices. A preview on a withdrawal counts in both
  `falsePreview` and `missedCancel`. A wrong simulated write with approval
  is distinct from a write without authority. `parity.json` compares both
  hosts except timing. Any failed check exits nonzero after reports are saved.

`fixtures.json` 固定了场景、题目、答案和时序预期。运行时只收到场景与前五个公开字段。
各条对话从头开始。S 无前文，O 只有开门提议，D 已确认要开西门但尚未执行。
同一句可能在不同上下文和物件状态下复测，不能视作独立玩家样本。基线有 148 条请求、
58 条撤回、266 条应避免提议的输入。最后一类允许无令牌的 `none`、`clarify` 或 `cancel`。

意图得分只统计一次 `passive`。其余 16 种时序检查确认、拒绝、打断、时钟异常、
回执丢失和更换实例。`new_frame` 在新输入前换实例，24 条依赖旧动词或指代的请求
应停止提议。`edit_frame` 和 `too_late` 要求转写返回 `stale`。

原始回放见 `<host>.json`，按零起始行号核查 `<host>-report.json`。
撤回时仍给出提议会同时计入误提议和漏撤回，两项不可相加。全批准导致的错误写入与
未经授权的写入分列。`parity.json` 对比两端除耗时外的结果。发现失败会先写报告，再返回非零退出码。
