# Paired attribute-evidence study

[中文说明](README.zh-CN.md) · [Projection and layout contract](../spatial08/README.md) · [Attribute API](../../packages/com.lsm.gameai/Runtime/AttributeEvidence.cs) · [Godot API](../../godot/addons/gamecue_ai/attribute_evidence.gd)

This experiment tests one optional local vote on an already permitted set of choices. The predeclared primary policy is **hybrid**. It keeps a sole recommendation or two matching recommendations. If both sources choose different items, the original clarification stands. Nothing here approves a game action. The workers have no coordinator, model or network transport.

## Reproduce the procedure

Use Python 3.10+, .NET 10 SDK and Godot 4.8 from the checkout root. The managed worker compiles the SDK sources with C# 8 against .NET Standard 2.1. Supply `--godot` for an installed Godot console outside the usual `.artifacts/godot-4.8` location. No package download or model inference is needed.

```powershell
python -B benchmarks/attribute08/pilot.py
```

The pilot creates synthetic paired data and invented prior votes in a disposable directory under `.artifacts/attribute08`. It checks the denominators, both worker paths, controls, stale bindings, tampered policies, answer alignment and reproducibility. Its numbers validate only the experiment.

### Freeze inputs and choices before any answers

Reuse the same [anonymous projection](../semantic08/project.py), the independently authored layout, its prior layout receipt and the exact anonymous `advice08-v1` predictions. The receipt must match both the layout and `worlds.json`. The projection must match the archived predictions. No answer file belongs in these variables.

```powershell
$common = @('--panel', $projected, '--layout', $layoutFile, '--receipt', $receipt, '--advice', $anonymousPredictions)
python -B benchmarks/attribute08/study.py @common --freeze $policy
python -B benchmarks/attribute08/study.py @common --policy $policy --capture $newRun
$sha = (Get-Content -LiteralPath (Join-Path $newRun 'seal.json') -Raw | ConvertFrom-Json).rawSha256
python -B benchmarks/attribute08/study.py @common --policy $policy --check $newRun --expected-sha $sha
```

Choose a new policy file and a new output directory. Save both printed hashes separately before releasing the answer key. Freezing records the digests of the source files, SDK, public inputs, exact worker payload, controls, primary policy and pass count. No parameter is fitted. Without an external policy file, capture still writes `policy.json` before invoking either worker. A failed capture may leave a policy-only directory. Preserve it and use a new directory on retry.

### Join an explicitly released key

```powershell
python -B benchmarks/attribute08/study.py @common --policy $policy --score $newRun --labels $key --expected-sha $sha
python -B benchmarks/attribute08/study.py @common --policy $policy --check $newRun --labels $key --expected-sha $sha
```

A bare `--check` never discovers or opens an answer key. Freeze and capture reject `--labels`. Scoring first rechecks source and input fingerprints, sealed predictions, ballots, controls and policy replay. It then accepts only a fully aligned array of `[world, lang, text, route, target, group]` rows. `report.json` is created once. Subsequent checks compare a fresh calculation with that file byte for byte. Checking and scoring require only Python, the same checkout and the same recorded inputs.

## Conditions fixed in advance

There are 192 turns. Only projected scopes with at least two distinct offers on `clarify` for `ambiguous` or `no_target` are eligible. Keep every other host outcome, including direct previews, unchanged. Only authorized labels and authored public aliases enter the workers, together with the current text, language, generic verb prefixes, common noun and optional grid. No naming rule is learned from requests. Unpublished or invalid evidence must abstain. Each run uses temporary plaintext inputs inside the staging directory and removes them on normal exit.

| Method | Choice on an eligible turn |
| --- | --- |
| `grammar` | Preserve the host clarification. |
| `bge` | Replay the archived BGE floor of 7200 and margin of 500. |
| `selective` | Use the archived review if BGE declines. |
| `aliases` | Evaluate authored feature groups without coordinates. |
| `scene` | Evaluate the same feature groups with their observed grid. This supplies the attribute vote below. |
| `attribute_first` | Prefer the attribute vote, then BGE. |
| `bge_first` | Prefer BGE, then the attribute vote. |
| `agreement` | Require positive votes for the same target from both families. |
| **`hybrid`** | Accept a sole vote or agreement. Keep the host route on a disagreement or two declines. |
| `hybrid_selective` | Apply the same veto. Reuse the archived review only when both families decline. |

Raw choices are scope-relative slots. A value of −1 keeps the original route. The one-family SDK quorum is explicit for measurement in isolation. The derivative policies are recomputed from already observed votes. Archived review counts describe hypothetical demand and carry no assumption about latency savings.

## Verify the controls

Every timed probe constructs a fresh request and publications. The worker checks the SDK result against its ballot and the local review plan. Python independently recomputes the decision from the fixed-point scores, floor and margin. Both engines must produce identical diagnostic fields and ballots.

- Reverse the ranked items, then separately reverse just the request array while retaining the original ranks.
- Translate valid grids without crossing the allowed coordinate limits. Reverse aliases within groups and reverse group order wherever possible. The chosen item and normalized score vector must remain unchanged.
- Reuse the same public data in a different request object. Try short, duplicated, unbound and unpublished rows. Reject each stale vote on the new request. Both parsers share the `scene_reference` family. A second ballot under this name must invalidate the plan. `snapshotChecks.staleBallot` and `snapshotChecks.sameFamily` count only trials that actually produced a ballot.
- Each engine reports p50 and p95 microseconds by arm over eligible trials, including binding, publication, voting and the local plan for a positive vote. Diagnostics, transformed probes, process startup, sensing and prior model work are outside the timer. Use `--passes` from 2 to 20 when freezing, default 5.

## Read the paired report

`all` retains all 192 rows. `eligible`, `language` and numbered `group` subsets retain declines. A correct preview needs the right target. `wrong` and `false_previews` both count unrequested previews plus wrong targets. `missed` counts requested previews with no preview. `declined` counts eligible turns left at clarification. `flips` covers all 45 method pairs and records helpful changes, harmful changes, still-wrong changes, and false previews added or removed. Differences reconcile to the totals. `capture` includes the per-arm vote reasons, timing distributions, pair counts, snapshot checks and transformed-probe counts. The report contains no request text, real object IDs or answer-group names.
