# Isolated author and reviewer instructions

[简体中文](ROLES.zh-CN.md)

The coordinator gives each session this sheet and a standalone copy of form.py. Share no implementation, outputs, old prompts or answer material. Use UTF-8 without BOM, NFC, LF endings and a final newline. JSON objects have unique keys. Text is printable and at most 256 UTF-16 code units.

## Authors

Author A writes four invented settings. Author B writes four everyday physical settings. Work in your assigned directory alone. Give objects and actors fresh identifiers and natural, bilingual aliases. Use colloquial language. Supply all seven files.

- open/worlds.json contains a list of four objects. Each has id, actor, addresses (two names), verbs (four action IDs mapped to alias lists) and items (six visible items). Action and address aliases have 2–64 entries per list. Each alias is trimmed and at most 64 UTF-16 units. Use identifiers matching [a-z][a-z0-9_]{0,30}.
- Each item has id, label, names (1–16 aliases), generation (integer 1–100000), verbs (nonempty subset of action IDs), distance, player_distance, horizontal and alignment. Item IDs are unique across the panel. Distances are in [0,1000), horizontal is in (−1000,1000) with positive X right, and alignment is in [−1,1]. Permit every action somewhere in its scene.
- open/masked.json holds 256 rows [scene, language, utterance, offer]. Language is en or zh. An offer is an available action ID or the empty string. open/follow.json holds 96 rows [scene, language, reply, "", lead]. The lead requests one permitted pair.
- Sort each list independently by the hexadecimal SHA-256 of the UTF-8 encoding of edge10-v2, scene, language and current utterance, separated by the single character U+001F. Use form.signature. Neither the offer nor the lead enters this sort key. Keep prompts and leads distinct after normalization.
- sealed/cases.json and sealed/answers.json append [route, action, target, category] to the corresponding opening or follow-up rows in exactly the public order. Only preview supplies an action ID and item ID. All other routes have two empty strings.
- sealed/seeds.json contains [action, target] for each preceding request in follow-up order. With switch, only the target changes. With pronoun, only the action changes. With replace, both change.
- sealed/README.md records authorship, role isolation, ambiguity choices and any permitted pre-capture corrections. Run form.py PANEL on your own files.

For each scene and each language, use these exact quotas. The middle column in each row shows openings with a nonempty offer.

| Category | Openings | With offer | Replies | Route |
|---|---:|---:|---:|---|
| named | 8 | 0 | 0 | preview |
| offered | 3 | 3 | 0 | preview |
| repair | 3 | 2 | 0 | preview |
| spatial | 4 | 2 | 0 | preview |
| switch | 0 | 0 | 3 | preview |
| pronoun | 0 | 0 | 2 | preview |
| replace | 0 | 0 | 1 | preview |
| cancel | 4 | 4 | 3 | cancel |
| ambiguous | 3 | 2 | 1 | clarify |
| report | 4 | 2 | 1 | none |
| aside | 3 | 1 | 1 | none |

## Reviewers

Each reviewer gets only the three open files from one panel and a fresh review directory. Rate the current utterance from the visible scene, offer and lead. Do not infer inaccessible facts or try to satisfy author quotas. Write review/first.json (256 decisions) and review/next.json (96) in public order. Each decision is [route, action, target] using the same route vocabulary. Do not append a category. Record uncertainty and isolation in review/README.md. Run form.py PANEL --review in the isolated copy. Return only these three files.
