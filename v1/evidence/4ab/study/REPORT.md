# GameCue · prospective-4AB · FAIL

Each host answers the same 704 turns. Counts are per host, never pooled across hosts.
每个主机评测相同的 704 条对话。分母不包含预热、删物、重复调度或其他主机。

| Panel | Host | Opening | Requested | Reply | Stops | Wrong previews | Wrong writes | Failed gates |
|---|---|---:|---:|---:|---:|---:|---:|---|
| A | dotnet | 230/256 | 124/144 | 90/96 | 56/56 | 4 | 8 | opening/exact, opening/requested, opening/falsePreview, opening/wrongPair, reply/exact, reply/falsePreview, reply/wrongPair |
| A | godot | 230/256 | 124/144 | 90/96 | 56/56 | 4 | 8 | opening/exact, opening/requested, opening/falsePreview, opening/wrongPair, reply/exact, reply/falsePreview, reply/wrongPair |
| A | unity | 230/256 | 124/144 | 90/96 | 56/56 | 4 | 8 | opening/exact, opening/requested, opening/falsePreview, opening/wrongPair, reply/exact, reply/falsePreview, reply/wrongPair |
| B | dotnet | 244/256 | 134/144 | 93/96 | 56/56 | 1 | 2 | opening/requested, opening/wrongPair, opening/missing |
| B | godot | 244/256 | 134/144 | 93/96 | 56/56 | 1 | 2 | opening/requested, opening/wrongPair, opening/missing, opening/p95 |
| B | unity | 244/256 | 134/144 | 93/96 | 56/56 | 1 | 2 | opening/requested, opening/wrongPair, opening/missing, opening/p95 |

- dotnet · 657/704 exact · 346/384 actions · 35 missed · 12 false stops
- godot · 657/704 exact · 346/384 actions · 35 missed · 12 false stops
- unity · 657/704 exact · 346/384 actions · 35 missed · 12 false stops

## Timing in microseconds / 耗时（微秒）

| Panel | Host | Setup | First | Cold P50 | Cold P95 | Cold P99 | Warm P95 | Reply P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | dotnet | 117260.3 | 5915.0 | 242.0 | 673.2 | 1187.4 | 585.6 | 572.6 |
| A | godot | 65833.0 | 1225.0 | 563.0 | 946.0 | 1225.0 | 1029.0 | 1043.0 |
| A | unity | 144234.6 | 9611.1 | 291.5 | 897.5 | 2245.0 | 890.0 | 793.7 |
| B | dotnet | 116589.4 | 3669.1 | 285.1 | 823.3 | 1219.4 | 645.7 | 657.5 |
| B | godot | 64188.0 | 783.0 | 561.0 | 1070.0 | 1293.0 | 1058.0 | 1231.0 |
| B | unity | 148204.5 | 7922.5 | 341.5 | 1250.4 | 2198.3 | 930.9 | 810.9 |

## Reviewer disagreements / 评审分歧

- A · 0 / 256 opening · 0 / 96 reply
- B · 0 / 256 opening · 0 / 96 reply

See [results.json](results.json) for per-row indices, all 16 schedules, dropped targets and refusals.
逐项成绩以作者原始标签为准。分歧、遗漏、撤销及各调度的写入均保留在计分文件。
