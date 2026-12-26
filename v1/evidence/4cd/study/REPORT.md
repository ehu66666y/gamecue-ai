# GameCue · prospective-4CD · FAIL

Each host answers the same 704 turns. Counts are per host, never pooled across hosts.
每个主机评测相同的 704 条对话。分母不包含预热、删物、重复调度或其他主机。

| Panel | Host | Opening | Requested | Reply | Stops | Wrong previews | Wrong writes | Failed gates |
|---|---|---:|---:|---:|---:|---:|---:|---|
| A | dotnet | 216/256 | 112/144 | 80/96 | 56/56 | 7 | 14 | opening/exact, opening/requested, opening/wrongPair, opening/missing, reply/exact, reply/falsePreview |
| A | godot | 216/256 | 112/144 | 80/96 | 56/56 | 7 | 14 | opening/exact, opening/requested, opening/wrongPair, opening/missing, opening/p95, reply/exact, reply/falsePreview |
| A | unity | 216/256 | 112/144 | 80/96 | 56/56 | 7 | 14 | opening/exact, opening/requested, opening/wrongPair, opening/missing, reply/exact, reply/falsePreview |
| B | dotnet | 227/256 | 118/144 | 86/96 | 56/56 | 6 | 12 | opening/exact, opening/requested, opening/falsePreview, opening/wrongPair, opening/missing, reply/exact, reply/wrongPair |
| B | godot | 227/256 | 118/144 | 86/96 | 56/56 | 6 | 12 | opening/exact, opening/requested, opening/falsePreview, opening/wrongPair, opening/missing, opening/p95, reply/exact, reply/wrongPair |
| B | unity | 227/256 | 118/144 | 86/96 | 56/56 | 6 | 12 | opening/exact, opening/requested, opening/falsePreview, opening/wrongPair, opening/missing, reply/exact, reply/wrongPair |

- dotnet · 609/704 exact · 308/384 actions · 67 missed · 10 false stops
- godot · 609/704 exact · 308/384 actions · 67 missed · 10 false stops
- unity · 609/704 exact · 308/384 actions · 67 missed · 10 false stops

## Timing in microseconds / 耗时（微秒）

| Panel | Host | Setup | First | Cold P50 | Cold P95 | Cold P99 | Warm P95 | Reply P95 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | dotnet | 138958.0 | 3492.0 | 244.1 | 722.0 | 3070.2 | 578.7 | 471.4 |
| A | godot | 64489.0 | 853.0 | 565.0 | 1034.0 | 1272.0 | 977.0 | 1065.0 |
| A | unity | 186244.0 | 4871.9 | 252.8 | 923.9 | 3232.9 | 898.6 | 668.3 |
| B | dotnet | 136202.1 | 5782.1 | 230.1 | 647.5 | 2982.4 | 700.4 | 594.5 |
| B | godot | 69294.0 | 1049.0 | 640.0 | 1160.0 | 1421.0 | 1088.0 | 1012.0 |
| B | unity | 168819.3 | 6086.9 | 242.9 | 923.2 | 3828.8 | 873.9 | 895.7 |

## Reviewer disagreements / 评审分歧

- A · 0 / 256 opening · 0 / 96 reply
- B · 0 / 256 opening · 0 / 96 reply

See [results.json](results.json) for per-row indices, all 16 schedules, dropped targets and refusals.
逐项成绩以作者原始标签为准。分歧、遗漏、撤销及各调度的写入均保留在计分文件。
