# Command guard equivalence

From the repository root with CPython 3.11, run the structural check alone or add .NET 10 and a Godot 4.8 console executable for the native comparison.

```powershell
python -B experiments/coop09/routing/checks/lanes/proof.py
python -B experiments/coop09/routing/checks/lanes/run.py --engine .artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe
```

The check covers all **144** expressions in both original readers, including the 15 after `echo`. It reads the actual generated C# and Godot tables. The existing generator uses delexicalized developer utterances to estimate costs. The comparison inputs come from the grammar and invented strings only. No answer table, trained speech head or holdout is used.

## What the proof checks

1. An independent splitter compares multisets of all 784 top-level alternatives. The exact expressions for cancellation and ordinal extraction remain intact. Only Boolean checks can change evaluation order.
2. Unpack the 1,940 literal keys, defaults and per-expression masks. Seven lane bits leave bit 7 free for the true-result cache. Each trigger is one to three nonzero BMP units.
3. For each lane, start with the empty suffix. Read the expression as possible paths. A state remembers the longest suffix that might start a trigger. Discard paths as soon as they consume a trigger. Union alternatives and close repetitions. Treat boundaries and lookarounds as unconstrained zero-width steps, and broad character classes as reaching any suffix state. This deliberately overestimates possible trigger-free paths. An empty final set proves every accepting path must activate a lane bit.

All 415 optimized lanes and all 144 original gates passed. The first 129 expressions account for 383 lanes. This proof concerns Boolean reachability for this grammar and uses CPython's internal `re` parse tree. It does not assert equal execution time or identical regex timeout behavior.

## Native checks and diagnostics

In isolated scratch projects, each engine compares direct original regex matches with the original and optimized gates, individual lane matches, cached hits, ordinals, spatial axes and clause policies. Every top-level alternative contributes a synthetic example before deduplication. Each lane must match at least once. The 1,149 guard inputs include unusual punctuation, Latin/Han boundaries, private-use markers and supplementary-plane characters. Public calls cross 306 utterances with two visible frames and two offered-action states. Supplying internal markers as user text must fail closed.

The comparison found **zero within-engine changes** in 1,224 public calls per port. It also reported 28 pre-existing cross-engine differences across seven mixed-language strings. With `拿` mapped to `lift`, visible `红盒` and no offered action, `don't给我拿红盒` yields a preview in .NET and a withdrawal in Godot. `ivy says先拿红盒` yields a preview in .NET and reported speech in Godot. These examples leave a Han character adjacent to an English word after masking. The original engines disagree on a word boundary there. The check prints those differences separately from optimization failures. It measures the original command grammar and the lane replacement in isolation.

## 中文说明

第一条命令只做结构检查，第二条还会在隔离项目里运行两个引擎。当前语法有 144 条表达式，包含 `echo` 后面的 15 条。独立检查核对 784 个顶层分支、1,940 个索引键以及全部 415 个优化分组。把断言放宽、把未知字符视为可能到达任意后缀后，仍找不到能避开所有索引词的接受路径。这个结论限定于当前语法的布尔匹配，不涵盖耗时与超时行为。

每个引擎分别拿自己的原始正则作参照，检查 1,149 条内部输入和 1,224 次公开调用。公开输入来自自建语句，不查询答案或留出集。优化前后同一引擎的结果完全一致。两个引擎原本在七句中英混写上存在 28 次公开调用差异。例如 `don't给我拿红盒` 在 .NET 中给出预览，在 Godot 中撤回。`ivy says先拿红盒` 在 .NET 中给出预览，在 Godot 中识别为转述。根因涉及拉丁字母紧邻汉字时的单词边界。脚本单列这些差异，便于上层读取器另行处理。
