# Which sample is above the brass disk?

[简体中文](SCENE-REFERENCE.zh-CN.md) · [Perception](PERCEPTION.md) · [Runnable examples and checks](../tests/scene_reference/README.md)

The player says “Inspect the one immediately above the brass disk.” The host has already checked the action and offered three visible, permitted samples. The grid below uses **X increasing right and Y increasing down**.

| Y | X = 0 | X = 1 |
| --- | --- | --- |
| 0 | Glass ring | Empty |
| 1 | Brass disk | Glass disk |

The brass disk is the only anchor with both features. One cell above it is the glass ring. “检查黄铜圆片正上方的那个” gives the same answer. For “inspect the glass sample”, ask **“The ring or the disk?”** Both matches are valid.

`SceneReference` is an optional local advisor. It reads a small public vocabulary and the current grid. It has no action detector, memory, model, scene access or network client. Nothing calls it by default. A match can contribute one vote toward a preview.

## Offer the current scene

1. Let the host handle cancellation, permissions and the action first. Use the complete set of 1–8 currently offered choices for that action. Even an anchor must belong to that set. Never add a hidden or remembered object to make a sentence work.
2. Pair each fresh public choice with the features and grid cell the host observed for it. Each inner list names **one feature** in interchangeable words. Shared nouns such as `sample` carry no distinguishing information. The optional prefixes are exact host-approved phrases at the start of a clause. They grant no authority.
3. Publish exactly one row per choice. Sort by temporary rank from 1 through N. Each publication binds to that particular request and choice object. A new request rejects the old rows even when public labels and ranks are unchanged. In Godot, use the deeply read-only request from `begin_review()`.
4. Discard the rows when the scene, permission set or turn changes. The host owns freshness, including movement within a turn. Recheck the current frame before showing a preview and again before applying a confirmed action.

### C# 8 and .NET Standard 2.1

The following code assumes the current coordinator job and the three corresponding choice objects. The [tested shelf helper](../tests/scene_reference/Shelf.cs) includes the invalid-publication guard.

```csharp
using System;
using LSM.GameAI;

public static class Shelf
{
    public static ReviewVote Propose(ReviewRequest current, ReviewChoice brassDisk,
        ReviewChoice glassRing, ReviewChoice glassDisk)
    {
        var brass = new[] { "brass", "黄铜" };
        var glass = new[] { "glass", "玻璃" };
        var disk = new[] { "disk", "disc", "圆片" };
        var ring = new[] { "ring", "环" };
        var rows = new[]
        {
            SceneReference.Publish(current, brassDisk, new[] { brass, disk }, 0, 1),
            SceneReference.Publish(current, glassRing, new[] { glass, ring }, 0, 0),
            SceneReference.Publish(current, glassDisk, new[] { glass, disk }, 1, 1)
        };
        if (Array.Exists(rows, row => row == null)) return null;
        Array.Sort(rows, (a, b) => a.Rank.CompareTo(b.Rank));
        return SceneReference.Vote(current, rows, new[] { "sample", "样本" }, new[] { "inspect", "检查" });
    }
}
```

Pass `job.Request` as `current`. A null vote means there is no recommendation. Given another independent vote from that same observation, call `ReviewPlan.Combine(current, new[] { spatial, independent })`.

### Godot 4.8

The [tested Godot helper](../tests/scene_reference/shelf.gd) uses ordinary arrays. Keep the coordinator's request and choice dictionaries by identity.

```gdscript
extends RefCounted
const Ref := preload("res://addons/gamecue_ai/scene_reference.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")


static func propose(current: Dictionary, brass_disk: Dictionary, glass_ring: Dictionary,
		glass_disk: Dictionary) -> Dictionary:
	var brass := ["brass", "黄铜"]
	var glass := ["glass", "玻璃"]
	var disk := ["disk", "disc", "圆片"]
	var ring := ["ring", "环"]
	var rows := [
		Ref.publish(current, brass_disk, [brass, disk], 0, 1),
		Ref.publish(current, glass_ring, [glass, ring], 0, 0),
		Ref.publish(current, glass_disk, [glass, disk], 1, 1),
	]
	if rows.any(func(row): return row.is_empty()):
		return {}
	rows.sort_custom(func(a, b): return a.rank < b.rank)
	return Ref.vote(current, rows, ["sample", "样本"], ["inspect", "检查"])
```

An empty dictionary means there is no recommendation. If both votes are present, use `Plan.combine(current, [spatial, independent])`. Neither engine sends anything during this step.

## What counts as evidence

| Public expression | Rule |
| --- | --- |
| `glass disc` · `玻璃圆片` | Intersect all published features. Explicit `and` and `且` also work. |
| `brass disk, no, glass ring` · `不是黄铜圆片，是玻璃环` | Accept one explicit correction with a recognizable discarded phrase. A bare negative or ambiguous “no glass” abstains. |
| `left of the glass disk` · `玻璃圆片左边` | Left and right share a row. Above and below share a column. A gap is allowed. |
| `immediately above the brass disk` · `黄铜圆片正上方` | Require a single grid step. No search for the nearest occupied cell. |
| `next to the ring` · `与环相邻` | Require one step along one axis. |
| `diagonal to the ring` · `与环对角` | Require equal nonzero absolute X and Y offsets. |
| `between the A and the B` · `甲和乙之间` | Require two distinct, unique anchors and a point strictly inside their straight line segment. |
| `rightmost glass sample` · `最右边的玻璃样本` | Take the extreme among matching samples. Equal coordinates along the selected axis produce a tie. |

For diagnostics, use `SceneReference.Resolve(phrase, rows, nouns, actionPrefixes)` or `Ref.resolve(phrase, rows, nouns, action_prefixes)`. Unbound rows such as `new SceneCandidate(1, new[] { glass, ring }, 0, 0)` or `{"rank": 1, "features": [glass, ring], "x": 0, "y": 0}` work here. Only published rows can vote. The ballot always recomputes from the whole current public text.

- `Index` is zero-based in the ranked rows. A value of `-1` means ask or abstain. `Matches` counts surviving targets, `Clues` counts named feature mentions in the interpreted clause including anchors. `Relation`, `Immediate`, `Corrected` and `Reason` explain the interpretation. Godot uses lowercase field names.
- `ambiguous` or `ambiguous_anchor` calls for a distinguishing feature. For `unknown_word`, `no_match`, `missing_anchor`, `conflict` or an incomplete correction, ask for a new description. For `missing_geometry`, `duplicate_cell` or invalid input, refresh the publication. Never use list order to break a tie.
- One fixed `scene_reference` family contributes 10000 for the selected choice and zero elsewhere, in **request array order**. The floor and margin are both 10000. These are binary evidence values. The ordinary two-family quorum still applies. Repeating this advisor cannot supply the second vote. A lone offered choice stays nondecisive. No vote authorizes an effect.
- Keep rows, grids and alias groups local. The diagnostics contain only counts, an index, flags and fixed codes. The ballot refers to the existing public request. It adds no object identifiers or scene metadata.

## Limits

Use a complete public description of each choice. Omitted features cannot be inferred. Supply 0–8 groups per row, 1–8 aliases per group, at most 16 common nouns and 16 action prefixes. Terms are at most 48 characters and 16 words or Han characters. The phrase limit is 256 characters. ASCII words, digits, hyphens and Han characters are supported. Whole English words and longest declared terms are matched. ASCII case is folded except for an explicitly published letter `A`, which is distinct from the article `a`. Keep terms distinct from grammatical operators. Avoid giving one compound alias a competing literal meaning.

Both coordinates are optional together for attribute-only matching. A spatial request requires **every** row to have a distinct integer cell, each component from −32767 through 32767. Use one declared view frame for the entire turn. Depth, continuously moving geometry, nested relations, pronouns from old turns and arbitrary free-form speech are outside this grammar. For a simulation, the cell describes a public observation only. The host still handles motion planning and safety constraints.

## Conversational attribute evidence

When someone says “Could you bring over the blue square, please?”, a strict spatial parser can decline the extra words. The optional `AttributeEvidence` reader recognizes whole public aliases, intersects their candidate sets and ignores unmatched words. Pass the same published rows, nouns and action prefixes as above. It accepts 2–8 current choices. A shared feature such as *blue* can narrow the set without silently choosing the first blue item. Letter runs stay whole, so *blueberry* cannot select *blue*.

```csharp
var hint = AttributeEvidence.Vote(request, rows, nouns, prefixes);
```

```gdscript
const Attributes := preload("res://addons/gamecue_ai/attribute_evidence.gd")
# In the callback for this observation
var hint := Attributes.vote(request, rows, nouns, prefixes)
```

Both readers use the `scene_reference` family. Pick one for a request. A successful ballot uses a binary 10000 score to denote a unique match within this restricted vocabulary. It has no statistical confidence interpretation. With the default quorum of two, add an independent family such as a similarity model. Catch missing or disputed evidence locally. This reader cannot authorize a verb, confirm a receipt or establish that the requested action is feasible.

**Which object is the reference point?** Suppose the tag *globe* describes a window above a globe. Treating that window as the globe would select the wrong window. By default the conversational path abstains on relative references. Only pass `allowRelativeAnchors: true` (the fifth argument in GDScript) if you know all anchor aliases describe the objects themselves. Absolute corners and the centre require complete integer coordinates. An empty corner, a missing coordinate, a half-cell centre or duplicate cells means abstain. Run a new query after any change.

**Unknown details matter.** If only *blue* is registered, “blue with the missing clasp” might describe an absent object. The reader blocks many negative, alternative and reported phrases, but it cannot recognize every qualifier. Publish distinguishing features, include unavailable examples in testing and ask the player to confirm the visible label. For critical choices use exact selection or clarification. The [two-engine example](COORDINATION.md) illustrates the control flow. The [independent recordings](../benchmarks/meaning08/PROTOCOL.md) preserve the original measurements including the errors that led to the more conservative default.
