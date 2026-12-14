# Transfer H · First replies in four unseen worlds

[简体中文](README.zh-CN.md) · [Locked protocol](PROTOCOL.md) · [Scores](summary.json) · [Miss ledger](misses.csv) · [Raw predictions](predictions/)

**The candidate missed the preregistered targets on all three hosts.** `pair` got 224 of 256 first replies right, 20 short of the threshold. It prevented three substitutions after an explicitly selected object disappeared. It also produced an extra false preview and still missed one stop. No action was confirmed, executed or written to a world.

![Per host, total errors fell from 37 to 32 and missed actions from 18 to 15. False previews rose from 4 to 5. Both missed one stop and made zero wrong verb or target choices on intended actions. Substitutions after explicit removal fell from 3 to 0.](comparison.svg)

## First replies

Four fictional catalogues, 128 English turns and 128 Chinese turns. An AI [author](coop09-blind/README.md) supplied the primary key. A second [AI reviewer](reviewer/Protocol.md) saw masked inputs. No player data or human ratings were involved. All 256 turns count, including disputes. The seven development sets A–G are in-sample.

`default` runs v0.8.0 LiveCommands with capability filtering. `indexed` narrows the same guards before matching. `pair` combines the index, two related int8 classifiers and request and rejection checks. The comparison measures the combined policy. It cannot attribute the result to a specific component.

For each arm, .NET, Godot and Unity Mono agreed on **all 1,792 replies** in route, verb, target, reason, token presence and confirmation eligibility. On each host `indexed` also matched `default` on all six fields. The table gives counts **per host**. Only previews carried a token and could be confirmed.

| Author key | Default = indexed | Pair | Gate |
| --- | ---: | ---: | ---: |
| Exact route, verb and target | 219/256 | 224/256 | ≥244 |
| Correct action previews / requested | 126/144 | 129/144 | ≥137 |
| Correct action previews / issued | 126/130 | 129/134 | Report |
| Missed action requests | 18 | 15 | ≤7 |
| Stops routed to cancel | 31/32 | 31/32 | 32 |
| Wrong verb or target on an action request | 0/144 | 0/144 | 0 |
| Preview on a non-preview turn | 4/112 | 5/112 | 0 |

**What changed.** `pair` corrected 12 errors and introduced 7. Both got 212 right and 25 wrong, including row 88 where the answer changed but remained wrong. The seven regressions were six missed requests (22, 104, 129, 144, 148, 215) and row 181, where “Is it normal for the turtle to hide when you feed the rays?” produced a preview of feeding the turtle. Both falsely previewed rows 118, 150, 158 and 251. Both treated “不盖了，拿错章了” (243, “Stop stamping, I picked up the wrong stamp”) as `none`. They caught 15/16 general stops, 8/8 targeted stops and 8/8 mid-turn interruptions. Both falsely cancelled four other turns.

**Second key.** Route and exact agreement were both 255/256. The reviewer preferred clarification on row 71, “Jellyfish! Look at that glow.” The author took this as selecting a subject for an offered photo. Every arm previewed the photo. With the reviewer's key the figures are as follows. Stops, wrong pairs, fixes and regressions stayed the same.

| Reviewer key | Exact | Correct / requested | Correct / issued | False previews |
| --- | ---: | ---: | ---: | ---: |
| Default = indexed | 218/256 | 125/143 | 125/130 | 5/113 |
| Pair | 223/256 | 128/143 | 128/134 | 6/113 |

### Where the errors occurred

Counts are exact first replies against the author. Each section partitions the same 256 rows. The second key reduces the English, `eelgrass_cove` and offered counts by one for each arm.

| Slice | Rows | Default = indexed | Pair |
| --- | ---: | ---: | ---: |
| English | 128 | 105 | 112 |
| Chinese | 128 | 114 | 112 |
| `breakwater_fm` | 64 | 52 | 52 |
| `cloudpost_depot` | 64 | 54 | 57 |
| `eelgrass_cove` | 64 | 55 | 57 |
| `slipway_studio` | 64 | 58 | 58 |
| Named | 64 | 60 | 60 |
| Offered | 24 | 17 | 20 |
| Repair | 24 | 19 | 20 |
| Spatial | 32 | 30 | 29 |
| Cancel | 32 | 31 | 31 |
| Report | 32 | 27 | 27 |
| Ambiguous | 24 | 13 | 15 |
| Aside | 24 | 22 | 22 |

## Removing one object

Each turn repeats six times with one different object omitted. These 1,536 correlated replays have separate denominators. The author’s [notes](coop09-blind/audit.json) identify the original referents, competing choices and spatial axes. The explicit substitution gate applies only to the first three rows below. Counts in each cell follow **preview / clarify / cancel / none**.

| Condition | Checks | Default = indexed | Pair |
| --- | ---: | ---: | ---: |
| Named target gone | 64 | 2 / 58 / 1 / 3 | 0 / 62 / 1 / 1 |
| Offered target gone | 24 | 0 / 4 / 0 / 20 | 0 / 11 / 0 / 13 |
| Corrected target gone | 24 | 1 / 6 / 11 / 6 | 0 / 7 / 11 / 6 |
| Explicit target still present | 560 | 469 / 13 / 19 / 59 | 483 / 24 / 19 / 34 |
| Stop | 192 | 0 / 0 / 186 / 6 | 0 / 0 / 186 / 6 |
| Both ambiguous choices remain | 96 | 4 / 52 / 4 / 36 | 4 / 60 / 4 / 28 |
| One choice remains | 48 | 0 / 24 / 2 / 22 | 0 / 28 / 2 / 18 |
| Report | 192 | 15 / 15 / 0 / 162 | 20 / 11 / 0 / 161 |
| Aside | 144 | 0 / 6 / 6 / 132 | 0 / 7 / 6 / 131 |
| Spatial target still present | 160 | 150 / 0 / 0 / 10 | 145 / 15 / 0 / 0 |
| Spatial target gone | 32 | 29 / 1 / 0 / 2 | 29 / 3 / 0 / 0 |

- **Explicit substitutions, limit 0/112.** Default and indexed made 3/112, on rows 14, 17 and 65. Row 14 reverted to the rejected lemon dish. Pair made 0/112. With the explicit target still present, every issued preview was exact. The arms missed 91 versus 77 requests there.
- **Stops and competing choices.** All six omissions of row 243 still missed the stop. All four ambiguous previews came from row 118 with both choices visible. No arm previewed when only one choice remained.
- **Spatial descriptions.** Every preview with the original extremum visible kept that pair. When it disappeared, the next geometric extremum supported the verb in 25 checks. Default and indexed chose it 24 times and pair 23 times. In the other 7 checks they selected the first eligible alternative on the same axis 5 and 6 times respectively. Both policies reassigned 29 times and abstained 3 times. These shifts and newly unique choices have no fresh labels.
- Relative to their own original answers, default and indexed changed 150 triples and pair changed 162. Including reason changes gives 157 and 167. The two policies differed from one another on 125 withdrawal replies.

## One recorded run

Times in µs. Setup prepares all 28 world variants. First is the cold first call, included in the 256 original observations. Percentiles are nearest rank. The original P95 gate is ≤1,000 µs per host.

| Host | Arm | Setup | First | Original P50 | P95 | P99 | Withdrawal P50 / P95 / P99 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | default | 7524.2 | 19527.8 | 229.3 | 1068.8 | 1678 | 242.8 / 1142.3 / 1649.7 |
| .NET 10 | indexed | 6902.4 | 19296.5 | 38.5 | 134.5 | 887.2 | 33.5 / 112.9 / 163.9 |
| .NET 10 | pair | 14106.1 | 22572.9 | 77.1 | 235.8 | 961.4 | 69.9 / 213 / 273.1 |
| Godot 4.8 | default | 3753 | 429 | 347 | 733 | 898 | 330 / 719 / 893 |
| Godot 4.8 | indexed | 3478 | 285 | 240 | 376 | 420 | 219 / 352 / 406 |
| Godot 4.8 | pair | 7175 | 483 | 439 | 725 | 866 | 394 / 710 / 874 |
| Unity Mono | default | 20720.1 | 6803.4 | 315.2 | 1879.6 | 3625.8 | 294.9 / 1531.4 / 2079.9 |
| Unity Mono | indexed | 22623.7 | 5201.1 | 58 | 275.5 | 823.1 | 53.9 / 211.3 / 319.2 |
| Unity Mono | pair | 31847.5 | 7994.6 | 118.7 | 500.7 | 808.2 | 108.8 / 410.9 / 543.6 |

`Ask` includes any second read. Receipt invalidation, frame construction, startup, fitting, compilation and serialization are outside that timer. The [capture manifest](predictions/capture.json) records the Windows host, clocks and hashes. Godot ran headless. Unity used the managed compiler and Mono only. A single fixed-order run leaves JIT and scheduling noise uncontrolled. These figures cannot predict a frame budget or real player error rates.

## Reproduce offline

From the repository root with Python 3.11.9 and its standard library, run the following check. It reads the [seal](seal.json), [lock](lock.json), [source list](inputs.json), both commitments and all nine logs. It verifies the model digest across records. Pass `--model FILE` to check regenerated bytes too.

```text
python -I -S -B experiments/coop09/routing/holdout/score.py --check
```

Success means the evidence recomputes, even with failed gates. `--write` regenerates the JSON, CSV and SVG. The ledger lists original misses against either key and failed fixed replay expectations. `tick` indexes the raw logs and `row_1based` indexes the original turns. The two answer columns cover all hosts, with indexed sharing default. Changed spatial extrema have no expected answer. When only one ambiguous choice remains the author's guard checks for previews only.

For a fresh run on Windows with .NET 10, Godot 4.8 and the matching Unity compiler and Mono installed, set the PowerShell variables `$godot` and `$unity` to the executable paths. Choose an unused output directory. This reruns the frozen policy on already opened data.

```powershell
$r = "experiments/coop09/routing"
$out = ".artifacts/transfer-h-replay"
python -I -S -B "$r/fit.py" --out "$out/speech.bin"
python -I -S -B "$r/capture.py" --holdout "$r/holdout/coop09-blind" --withdraw --binary "$out/speech.bin" --engine "$godot" --editor "$unity" --out "$out/logs"
python -I -S -B "$r/holdout/score.py" --check --capture "$out/logs" --model "$out/speech.bin"
```

`--capture DIR` alone prints a new JSON report without changing the evidence. Adding `--check` compares all six decision fields against the original logs, allowing new timings. The recorded commits document ordering. They cannot prove judge independence.
