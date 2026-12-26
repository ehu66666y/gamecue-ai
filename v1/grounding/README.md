# Select a visible item by class

[简体中文](README.zh-CN.md) · [First scene](../START.md)

Give Mint and Lily the tag `flora` and leave Vase untagged. With horizontal
positions −2, +1 and −5 respectively, “Inspect the leftmost plant” and
“帮我检查最左边的植物” both propose Mint. Register `inspect` and `检查` as forms
of the same verb in your scene. Supply only items the actor can perceive.

### C# 8

```csharp
var words = new[] { "Mint", "Lily", "Vase", "薄荷", "百合", "瓷瓶" };
var classes = new Dictionary<string,string> {
    { "plant", "flora" }, { "植物", "flora" }, { "potted plant", "flora" }
};
reader.SetGlossary(new SpeechGlossary(words, Array.Empty<string>(), classes));
```

### Godot 4.8

```gdscript
var book := Reader.Glossary.new()
var words := ["Mint", "Lily", "Vase", "薄荷", "百合", "瓷瓶"]
var classes := {"plant":"flora", "植物":"flora", "potted plant":"flora"}
if not book.load_nouns(words, [], classes):
    return false
reader.set_glossary(book)
```

The third argument is optional. A glossary copies up to 256 distinct aliases,
each at most 64 UTF-16 units before normalization. Use a short Chinese noun
(1–10 Han characters) or one to three English words ending in a noun of 2–32
letters, digits or hyphens starting with a letter. Use the singular form for
regular plurals. Avoid pronouns, directions, commands and counts. Aliases
must be distinct after case and whitespace normalization and must not be
standalone public item names. Tags match exactly, including case, and use
1–64 ASCII letters, digits, periods, underscores or hyphens. A bad vocabulary
throws `ArgumentException` in C# or returns `false` in Godot. Install a new
book only after successful validation.

Only an explicit spatial noun slot uses the map. The comparison includes
every current item carrying that tag, even if its verb is unavailable.
A sole member can verify a side or strong aim. Ranking requires at least
two members. “Of the two plants” and “这两株植物中，检查左边那株” require exactly two. A tie, missing
measurement or unavailable winner gives no preview. The reader asks the
host to verify the winner by its label before returning `spatial_tag`.
Keep the normal confirmation and settlement checks. A changed scene or
reinstalling even the same glossary retires the old receipt.

### When two distances matter

For “closest to us” and “离我们最近”, supply a distance from the actor and a
distance from the player for **every** member. Both rankings must produce
the same unique winner. A missing player distance, a gap of 0.001 units
or less, or conflicting viewpoints requests clarification. The engine
does not average the positions. With a phrase like “你把远处的棱镜校正，近处的我来”,
the far and near assignments must be opposite and the group must be a pair.

A noun such as `prism` registered both as a public word and a literal alias
of multiple observed items defines a local group. An absent `Jade prism`
in the public catalog does not enlarge it. A **visible** matching suffix
without the shared alias blocks this shortcut. If the only evidence for
`prism` is a suffix in other names, omitted public members still veto the
inference. A nickname marked as requiring a longer name never qualifies.
