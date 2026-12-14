# Godot 4.8 · 128 visible objects / 128 件可见物件

**Keep registration optional.** For repeated, immutable public rows, one direct request dropped from 1.77 ms to 1.38 ms at P95, or 1.05 ms with registration. Eight simultaneous requests still exceeded 2 ms. With fresh dynamic rows and full sensing the eight-actor P95 **rose** from 137.56 to 149.58 ms by default. Defer low-priority submissions before issuing a ticket. Keep cancellation and authority checks immediate.

**登记只适合反复使用的只读公开描述。** 直接提交通道的单人 P95 从 1.77 毫秒降到 1.38 毫秒，登记后为 1.05 毫秒。八人仍超过 2 毫秒。动态行加完整感知的八人 P95 在默认设置下从 137.56 **升到 149.58 毫秒**。可以在签发凭据前错开低优先级请求，撤销和权限检查要及时处理。

## Timings / 实测

P95 batch wall time in µs. Setup is a single separate measurement per arm in the same order, including construction of the public catalog and streams. The last column is the part spent registering rows in the third arm. The engine was already running.

数据均为微秒。前三列耗时是整批 P95。启动列按相同组序列出一次性建表和初始化时间，末列是第三组启动中登记描述所用的时间。未计引擎启动。

| Path / 路径 | Actors / 人数 | Before / 原版 | After / 更新 | Prepared / 登记 | Setup / 三组启动 | Prepare / 其中登记 |
|---|---:|---:|---:|---:|---:|---:|
| `direct` | 1 | 1,767 | 1,382 | 1,050 | 3,814 / 3,581 / 6,240 | 1,134 |
| `direct` | 8 | 16,755 | 14,281 | 11,939 | 6,150 / 5,494 / 14,858 | 8,875 |
| `dynamic` | 1 | 3,833 | 3,309 | 3,807 | 4,885 / 3,744 / 4,531 | 761 |
| `dynamic` | 8 | 28,115 | 28,360 | 27,841 | 3,717 / 3,654 / 9,620 | 5,868 |
| `sense` | 1 | 5,217 | 4,249 | 3,893 | 5,305 / 5,366 / 6,365 | 1,111 |
| `sense` | 8 | 40,201 | 30,432 | 30,289 | 3,706 / 3,746 / 9,455 | 5,700 |
| `sense_dynamic` | 1 | 20,474 | 19,867 | 19,678 | 3,532 / 3,558 / 4,205 | 716 |
| `sense_dynamic` | 8 | 137,559 | 149,581 | 138,318 | 3,535 / 3,817 / 9,304 | 5,764 |

- `direct` and `sense` use immutable public rows. The latter calls `Perception.sight` and `sample` on each refresh. Their dynamic counterparts deep-copy all rows on every observation and change generations and distances between batches. All paths filter 256 entries down to 128 three times per actor. No physics, rendering, network or real players were measured.
- `direct`、`sense` 复用只读公开行，后者每次刷新都调用 `Perception.sight` 和 `sample`。对应的动态组每次观测都深复制全部候选，并在批次间改变代次和距离。每个角色都独立筛选三次，每次从 256 件中选出 128 件。单台 Windows 主机无界面运行，未测物理、渲染、网络或真人识别率。
- `before` uses Git `7a79619`. `after` replaces only `live_commands.gd` and `perception.gd` with the versions in `d3665b6`. All use the pinned grammar. `prepared` also calls `stream.prepare(rows)` after configuration. Register only deeply frozen public rows. Continue supplying the current permitted list. Release names with `prepare([])` or reconfigure.
- 原版固定为 `7a79619`，更新组仅使用 `d3665b6` 中的上述两个脚本，所有组沿用同一语法。登记组还在配置后调用 `stream.prepare(rows)`，仅传入各层都只读的公开行。每次仍须提供当下获准的列表。调用 `prepare([])` 或重新配置即可释放登记的名称。

## Verification / 复核

Each group rotates all six execution orders in one process. After 18 warm-ups, 72 measured trials use alternating English and Chinese requests on one serial ledger per arm. All actors ask before confirmation, then settle and retry. Untimed controls exercise withdrawal, callback mutation, veto, disappearance and overflow. [Raw batches](results/batches.tsv) include one digest of decisions, guard counts and verified effects per row. [Results](results/report.json) include nearest-rank P50/P95 and hashes. `--check` independently recomputes the expected outcomes and statistics with Python 3.11+.

每档在同一进程轮换六种组序，预热 18 轮、计入 72 轮。各组独立使用一本共享账本，中英文交替，所有角色先提出请求，再依次确认、结算并重复探测。另测撤销、回调中变化、否决、目标消失和数量越界。离线复核重新计算每批决策、守卫次数和已验证效果的摘要，以及最近秩 P50、P95。共计 1,728 批、7,776 次角色请求。

```sh
python -B benchmarks/frames08/measure.py --check
python -B benchmarks/frames08/measure.py --run --godot godot --out .artifacts/frames08-new
```

A fresh run needs local history at the pinned revision, the Godot 4.8 stable console executable and a new output directory. If the addon changes, point `--sdk` at the two files matching the published hashes. Timing varies with machine load.

重新测量需本地保留指定提交、Godot 4.8 正式版控制台程序和未占用的输出目录。如果插件已更新，用 `--sdk` 指向含这两个指定哈希文件的目录。机器负载会影响计时。
