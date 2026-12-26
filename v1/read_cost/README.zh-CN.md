# C# 命令判定的搜索成本

[English](README.md)

构建器在组装后根据选定的 C# 规则生成保守的搜索表。可选的 CPython 正则解析器、图结构和已有预筛来自 [managed_speed](../managed_speed/README.zh-CN.md)。不支持的规则沿用原路径。只有生成的 C# 代码发生变化。

搜索从可能的 UTF-16 位置逐一开始。所有分支都要求首锚或尾锚时才应用对应限制。扩大重复范围、忽略断言或放宽字符范围可能留下额外候选，最终命中仍由原正则判定。遇到代理项、普通空格之外的空白字符，或累计扫描步数超过输入长度的六倍时，退回位置零。原正则从最早的候选位置搜索完整输入，捕获及超时参数不变。不缓存输入或决定。

## 复现

使用 Python 3.11 或更新版本，在仓库根目录运行。两个可信 Developer 包只相差本项优化，各次记录使用新的输出路径。提供 Unity 2022.3 编辑器路径后，仅使用内置编译器与 Mono，不启动编辑器。

~~~powershell
python -ISB -X utf8 v1/read_cost/test_install.py
foreach ($variant in @("before", "after")) {
    $kit = if ($variant -eq "before") { $before } else { $after }
    foreach ($hostName in @("unity", "dotnet")) {
        python -ISB -X utf8 v1/history.py --developer "$kit" --host $hostName --editor "$editor" --actions --record "$work/$variant-history-$hostName"
        python -ISB -X utf8 v1/reversals.py --developer "$kit" --host $hostName --editor "$editor" --require-safe --record "$work/$variant-rev-$hostName"
    }
    python -ISB -X utf8 v1/density/check.py --kit "$kit" --editor "$editor" --out "$work/$variant-density.json"
}
python -ISB -X utf8 v1/density/audit.py --kit "$before" --report "$work/before-density.json" --against "$work/after-density.json" --other-kit "$after"
~~~

逐行按原顺序对照，只排除 ticks。分别核对每个模式的 semanticDigest，单独记录 setupTicks、warmTicks 及超时数。完整保留各轮记录和失败结果。

## 已解盲开发回归

在 Windows、Unity 2022.3.62f2c1 Mono、.NET 10 上进行了一轮对照。每端各 20,004 行历史对话、9,216 行多句改口和 8,704 行可见性与生命周期事件的非计时字段全部相同。两包均无超时。系统调度和即时编译仍会影响单轮计时。

| P95，微秒 | Mono 原版 | Mono 候选 | .NET 原版 | .NET 候选 |
|---|---:|---:|---:|---:|
| 历史对话，仅预览 | 619.1 | 518.5 | 943.0 | 771.1 |
| 历史对话，确认 | 586.3 | 516.9 | 547.3 | 571.1 |
| 历史对话，回执丢失 | 799.7 | 512.9 | 293.2 | 298.4 |
| 多句改口 | 1084.6 | 788.7 | 913.2 | 800.5 |
| 128 件可见物体 | 493.9 | 372.5 | 537.7 | 350.9 |

.NET 的确认和丢回执两条路径本轮变慢。独立计数覆盖 6,668 条历史预览，在选中的 20 毫秒规则中，原先需要执行的 21,069 次正则搜索有 14,699 次可提前排除。这样能减少受系统调度影响的机会，不能保证消除超时。
