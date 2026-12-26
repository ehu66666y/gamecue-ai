# Managed reader search cost

[简体中文](README.zh-CN.md)

The builder derives a conservative search from each selected C# predicate after assembly. The optional CPython parser, the graph and the existing filters come from [managed_speed](../managed_speed/README.md). Unsupported rules retain their original path. Only generated C# changes.

The search restarts at each possible UTF-16 offset. It honors a beginning or end anchor only when every branch requires it. The model can admit extra candidates by widening repeats, ignoring assertions or accepting extra characters. It cannot issue a positive decision. Surrogate units, non-space whitespace and scans exceeding six transitions per input unit in total return offset zero. The original timed regex runs on the full input from the earliest remaining offset, with unchanged captures and timeout. No input or decision is cached.

## Verification

Run from the repository root with Python 3.11 or newer. Use trusted Developer builds that differ only in this optimization, separate empty output paths and the Unity 2022.3 editor executable. The probes use the bundled compiler and Mono without opening the editor.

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

Check the ordered rows, excluding only ticks. Compare each mode’s semanticDigest, record setupTicks and warmTicks separately, and count timeouts. Keep every completed or failed run.

## Disclosed development runs

One Windows comparison used Unity 2022.3.62f2c1 Mono and .NET 10. Each runtime returned identical non-timing fields on 20,004 historical dialogue rows, 9,216 revisions and 8,704 visibility and lifecycle events. Neither build timed out. Scheduling and JIT compilation still affect individual timings.

| P95 in µs | Mono before | Mono after | .NET before | .NET after |
|---|---:|---:|---:|---:|
| Historical preview | 619.1 | 518.5 | 943.0 | 771.1 |
| Historical confirmation | 586.3 | 516.9 | 547.3 | 571.1 |
| Historical lost receipt | 799.7 | 512.9 | 293.2 | 298.4 |
| Multi-clause revisions | 1084.6 | 788.7 | 913.2 | 800.5 |
| 128 visible items | 493.9 | 372.5 | 537.7 | 350.9 |

The .NET confirmation and lost-receipt paths were slower. A separate counter on 6,668 historical previews showed that 14,699 of 21,069 potential regex calls across the selected 20 ms rules could be ruled out. This reduces exposure to scheduling delays. It cannot guarantee zero timeouts.
