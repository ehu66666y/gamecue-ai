# C# 读者延迟回归

[English](README.md)

构建器在组装好 1.0.0-rc.1 读者后、加入新判别规则前调用本目录的 install。输入只包含已固定的源码和模型。正则预筛通过前缀、必要子串、有限尾长和有限状态机排除不可能的起点。只要存在候选，仍对完整原文执行原有带超时的正则。无法推导时沿用原路径。缺少 CPython 正则解析器时，构建器跳过这部分优化。

动作词表随读者建立索引，可见对象别名索引只归当前不可变 TurnContext 所有。仍逐字检查词界、最长匹配和重名冲突。五个评分模型共用同一份查找实现，当前调用独立记录已累加的特征。不会在索引里保存玩家输入、决策或确认票据。

## 复现

需要 Python 3.11 或更新版本、.NET 10 和 Unity 2022.3 的 Mono。在仓库根目录执行。$before 和 $after 分别指向可信且完整组装的两个 Developer 目录。隔离测速时，两个包使用相同的判别逻辑、模型及用例。候选包由构建器生成对应清单与校验值，不改动历史包。$work 指向新的可写目录，$editor 指向 Unity.exe。下列命令串行使用编译器和 Mono，不启动 Unity 编辑器。

~~~powershell
python -B -I -S -X utf8 v1/managed_speed/test_install.py
foreach ($variant in @("before", "after")) {
    $kit = if ($variant -eq "before") { $before } else { $after }
    foreach ($hostName in @("unity", "dotnet")) {
        python -B -I -S -X utf8 v1/history.py --developer "$kit" --host $hostName --editor "$editor" --actions --record "$work/$variant-history-$hostName"
        if ($LASTEXITCODE -ne 0) { throw "历史回放失败" }
        python -B -I -S -X utf8 v1/reversals.py --developer "$kit" --host $hostName --editor "$editor" --require-safe --record "$work/$variant-reversals-$hostName"
        if ($LASTEXITCODE -ne 0) { throw "改口回放失败" }
    }
}
~~~

按运行时和模式比较报告的 semanticDigest。逐行比对时仅排除 ticks，保持原始顺序。单独核对超时数。保留失败记录，必要时在新进程用新目录重跑整批，禁止拼接不同轮次。

## 开发机记录

本次使用 Windows、Unity 2022.3.62f2c1 Mono 和 .NET 10。以下是历史开发数据的一次对照，尚未加入后续判别层。系统负载和预热进度会影响长尾。

| P95，微秒 | Mono 原版 | Mono 候选 | .NET 原版 | .NET 候选 |
|---|---:|---:|---:|---:|
| 历史对话，仅预览 | 703.6 | 518.0 | 810.6 | 683.3 |
| 历史对话，确认并结算 | 704.3 | 520.7 | 458.1 | 552.6 |
| 历史对话，回执丢失 | 697.7 | 509.6 | 285.3 | 357.2 |
| 多句改口 | 1334.9 | 746.5 | 1217.5 | 695.2 |

每个运行时对照 20,004 行历史轨迹和 9,216 行多句改口。每套测试的四份完整无超时记录逐行比对，非计时字段全部一致。历史三种模式各保留 5,582/5,632 条正确历史判定、1,036/1,036 条回归、912/912 条撤销，错误写入为零。替换请求正确数为 3,066/3,072。两端多句 P95 都高于 0.5 毫秒，.NET 的确认和丢回执路径本次更慢。

原版 Mono 两次首轮测试各超时一次。历史回放第 3,357 行约 37 毫秒后返回 clarify，漏识别一条撤销。多句改口第 9,018 行约 52 毫秒后返回 clarify。两份失败记录均保留。表格采用新进程整批复跑结果，无法据此断定超时已消除。

另取公开密度测试中的 8 个场景，每个场景 128 个可见对象，仅测 384 条读者输入。Mono P95 从 905.4 降到 455.5 微秒，.NET 从 582.1 升到 725.4 微秒。这次抽测未覆盖密度测试全流程，也不能据此承诺所有硬件和场景都能提速。

五个模型在每个运行时分别对照 92,160 次评分，共 552,960 个结果逐位相同。.NET 线程分配计数显示，这些评分调用的累计分配从 635,310,320 字节降至 7,298,560 字节。该数字仅涵盖模型评分，不代表整个读者或 Mono 的分配量。
