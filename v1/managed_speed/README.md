# Managed reader performance checks

[中文](README.zh-CN.md)

The build installs this overlay on the assembled 1.0.0-rc.1 reader, before any new decisions. It adds no public APIs. The original timed regex runs on the whole subject at a conservative starting offset. Prefixes, mandatory substrings, bounded tails and finite-state screens come from fixed, case-sensitive patterns. An unsupported pattern keeps its ordinary search. Without the optional CPython regex parser the builder omits the screens.

The host vocabulary is indexed once. An immutable TurnContext owns its index of visible aliases. The full ordinal comparison, word boundaries, longest match and ambiguous IDs still apply. Five model heads share an ordinal token lookup and track duplicate feature offsets within one invocation. The indexes contain no requests, decisions or receipts.

## Reproduction

Use Python 3.11+, .NET 10 and Unity 2022.3 with Mono. Run from the repository root. Assign $before and $after to two trusted, fully assembled Developer folders. To isolate this optimization, keep the same reader rules, fixtures and models in both builds. Regenerate the candidate manifests and corresponding kit pin through the builder. Do not edit archived inputs or existing reports.

Use an empty writable directory for $work and the path to Unity.exe for $editor. Unity's compiler and Mono run without opening the editor. The two hosts should run serially.

~~~powershell
python -B -I -S -X utf8 v1/managed_speed/test_install.py
foreach ($variant in @("before", "after")) {
    $kit = if ($variant -eq "before") { $before } else { $after }
    foreach ($hostName in @("unity", "dotnet")) {
        python -B -I -S -X utf8 v1/history.py --developer "$kit" --host $hostName --editor "$editor" --actions --record "$work/$variant-history-$hostName"
        if ($LASTEXITCODE -ne 0) { throw "History replay failed" }
        python -B -I -S -X utf8 v1/reversals.py --developer "$kit" --host $hostName --editor "$editor" --require-safe --record "$work/$variant-reversals-$hostName"
        if ($LASTEXITCODE -ne 0) { throw "Reversal replay failed" }
    }
}
~~~

Compare semanticDigest in each host report for each mode and compare all rows in order after excluding only ticks. Count timeouts even if route or target looks correct. Retain failed attempts. If a retry is appropriate, use a fresh process and a new output path for the entire replay. Never merge attempts.

## Development measurements

Single local runs on Windows with Unity 2022.3.62f2c1 Mono and .NET 10. These are historical development inputs. Local load and runtime warm-up can affect the tails. The numbers describe the isolated overlay before later behavior changes.

| P95 in microseconds | Mono before | Mono after | .NET before | .NET after |
|---|---:|---:|---:|---:|
| History, passive | 703.6 | 518.0 | 810.6 | 683.3 |
| History, confirm and settle | 704.3 | 520.7 | 458.1 | 552.6 |
| History, lost acknowledgement | 697.7 | 509.6 | 285.3 | 357.2 |
| Multi-clause reversals | 1334.9 | 746.5 | 1217.5 | 695.2 |

Each complete comparison covered 20,004 history rows and 9,216 reversal rows per host. All non-timing row fields matched across the four complete, timeout-free traces per suite. Each history mode retained 5,582/5,632 historical decisions, 1,036/1,036 regression cases, 912/912 withdrawals and zero wrong writes. Replacement requests retained 3,066/3,072 correct outcomes. The two .NET execution paths were slower in this sample. The multi-clause P95 remained above 500 microseconds on both hosts.

Two earlier **baseline** Mono runs each timed out once. History row 3,357 returned clarify after about 37 ms and missed a withdrawal. Reversals row 9,018 returned clarify after about 52 ms. Both original runs were retained. The table uses complete fresh-process replays. Successful repeats do not establish that timeouts are gone.

A separate 384-row reader-only check used the eight public density scenes with 128 visible objects. P95 moved from 905.4 to 455.5 microseconds on Mono and from 582.1 to 725.4 on .NET. This subset excludes the full density protocol and the .NET result regressed. Neither these measurements nor the main replays establish a universal speedup or a hardware deadline.

An isolated comparison of 92,160 calls to the five model heads per host found 552,960 bit-identical output values. The .NET allocation counter measured 635,310,320 bytes before and 7,298,560 after for these calls alone. It does not measure the whole reader or Mono allocation.
