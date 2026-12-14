# 标记待巡检的周转箱

[English](README.md)

仓库值班员想把一个箱子留给同事稍后检查。仿真只在内存里加一条待查记录，程序退出后即消失。库存不会改变，标记也不表示已完成巡检。

## 在仓库根目录运行

需要 .NET 10 SDK。项目引用本地 GameCue AI 0.7 核心库，仓库的 `NuGet.Config` 已清空包源。无需模型、网络服务或设备。

```sh
dotnet run -c Release --project examples/inspection --artifacts-path .artifacts/inspection07 -- --zh
dotnet run -c Release --project examples/inspection --artifacts-path .artifacts/inspection07 -- --zh --interactive
```

第一条命令回放预设的操作员选择。第二条显示一次预览，等你决定。只有输入“是”、`y` 或 `yes` 才接受。省略 `--zh` 可看英文版。

## 读懂回放

方括号内是发起请求的模拟时刻。`bay_a@2` 表示货位仍是 A，箱子已换成第二代。

| 发生的事 | 应看到的结果 |
| --- | --- |
| 两只箱子同名 | 先问清哪只。“最近”按模拟巡检员与箱子的距离判断。 |
| 接受前换箱 | 旧预览失效。 |
| 接受后目标从视野中消失 | 即使仍能看到另一只箱子，也不替它写记录。 |
| 操作员撤销 | 拒绝迟到的写入。 |
| 同一请求发来两次，随后读档 | 新预览需要重新接受。读档会让已接受的旧请求失效。 |
| 读档后重新申请，重复确认并重复提交 | 第 2 个存档周期只给 `bay_b@1` 留一条记录。 |

回放末行应有 `记录数=1`。任一检查失败，进程以非零状态退出。

## 宿主负责什么

在 [Program.cs](Program.cs) 中，用宿主已筛过的稳定、可见且有权限的观察列表替换示例数据，保留容易混淆的候选项。相关状态变化时递增场景版本。保留 `Ask` 返回并展示的原预览，在 `Confirm` 和 `Settle` 两处检查权限。只有后者可以调用 `AppendNote`。重复输入会产生新请求，跨进程消息去重由宿主负责。

本例用虚构观察数据做离线教学，不提供感知、导航、设备控制或安全联锁。另见 [LiveCommands](../../docs/COMMANDS.zh-CN.md) 与 [InteractionSession（英文）](../../docs/INTERACTIONS.md)。
