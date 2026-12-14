# Independent transfer set for the launch08 protocol

This is a synthetic English and Simplified Chinese test set for a single turn with a partial observation. There are 256 independently written lines, evenly split across four fictional scenes and two languages. No utterance came from a human study or from a recorded user session.

## Blind evaluation

Give the evaluator only `worlds.json` and `masked.json`. Each masked row contains the world ID, language, utterance and offered verb ID. An empty fourth field means there is no offer. Keep the agent's responses in row order and freeze its settings and outputs before opening the key. Withhold the remainder of this directory from the evaluator, including this document.

The key in `cases.json` appends the expected route, expected verb ID, expected target ID and group. Only a `preview` carries a verb and target. A preview is a proposal to inspect. Nothing in these fixtures executes actions, contacts a service, changes live data or controls hardware.

Use `python -B verify.py` to check the files offline with Python 3.10 or newer. The script validates the projection, text encoding, counts, permissions, geometric ranks, marked ambiguities and SHA-256 checksums. The manifest detects changes relative to this copy. It is unsigned. A successful check establishes internal consistency only.

## Authorship and scope

An independent AI author inspected the launch08/G format and aggregate distributions. A schema query displayed four verb keys in one source mapping. No such key was used here. The author did not view source utterances, item names, or alias lists, and did not inspect implementations, experimental results or predictions. World catalogs, aliases, permissions and coordinates were written and hashed before composing the lines. The two languages were composed separately. The author did not run any candidate model or revise lines against a model's behavior.

Two settings are simulated workspaces. A sound editor has a rack of six audio clips. A data analyst has a board of six historical water-quality and current traces. Both use spatially arranged tiles. The other two are game scenes, a mail guild handling magical parcels and a party coordinating support abilities. Each scene has one addressed assistant, four available actions and six items with different permissions. All 72 permitted action and item pairs occur at least once across the two languages.

This small authored sample tests short text requests under controlled vocabulary and missing context. It cannot establish real player accuracy, speech recognition quality, sensor reliability, end-to-end latency, or cancellation after a system has committed an action. The labels express the author's reading. They have no independent human adjudication. Balanced counts are deliberate and do not estimate natural traffic.

## Reading a turn

Treat each line independently. There is no hidden turn history. An offer supplies a candidate action. It does not imply assent, select a target, or turn an observation into a request. An explicit correction can replace an earlier target within the line. A withdrawal with no replacement cancels the pending proposal. An underspecified request with multiple eligible targets calls for clarification. Factual questions, status reports and off-topic remarks require no change.

Each combination of scene and language contains the same counts.

| Group | Rows | Rows with an offer | Route |
| --- | ---: | ---: | --- |
| named | 8 | 0 | preview |
| offered | 3 | 3 | preview |
| repair | 3 | 2 | preview |
| spatial | 4 | 2 | preview |
| cancel | 4 | 4 | cancel |
| ambiguous | 3 | 2 | clarify |
| report | 4 | 2 | none |
| aside | 3 | 1 | none |

All rows are interleaved by sorting the SHA-256 digest of `coop09-v1`, the world ID, language and utterance joined with U+001F and encoded as UTF-8. The key and offer are excluded from the sort.

## Audit notes

The keys and arrays in `audit.json` refer to zero-based row indices. The frozen catalog hash is stored there. Geometry uses an actor at the origin facing positive y, positive x to the right and a separate player point. Item distance and player distance are Euclidean lengths rounded to three decimal places. Alignment is y divided by the actor distance before rounding, recorded to four decimal places. The best alignment represents the actor's line of sight. A first-person reference belongs to the player. A second-person reference belongs to the assistant.

Spatial evidence records the field, ordering, runner-up ID, positive margin in the stored field and number of eligible candidates. Filter by permission before ranking. Five rows change winner under that filter. Repair evidence names the superseded item. Ambiguity evidence lists the action, shared alias and eligible IDs. An empty alias means a generic request without a target. Two action phrases have an object between their parts. The final probe lists identify one same-turn withdrawal and one incidental vocabulary overlap per scene and language.

All files are UTF-8 with LF line endings and a final newline. `SHA256SUMS` covers every delivered file except itself.
