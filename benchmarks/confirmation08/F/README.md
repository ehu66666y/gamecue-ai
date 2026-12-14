# GameCue AI 0.8 transfer test F

This prospective test contains 256 AI-authored turns, 128 in conversational Mandarin and 128 in English. Each language was written independently. The turns are synthetic and measure behavior on a designed sample. They do not estimate how often these requests occur in live play.

A preliminary geometry draft had two pairs of equal distances to the companion. Adjusting one coordinate in each pair preserved the existing order by distance, player distance and horizontal direction. The revised worlds passed the structural audit and were sealed before all 256 final turns were written afresh. The discarded pilot contributed no exact normalized utterances. The world file's SHA-256 is `3f07b7164d36d8fc2eff01695e6d17ed839f41da1525bf80cb8a2f7706e6b06d`.

The only outside inputs inspected for this test were a structural checker and a historical fingerprint list. No implementation, other test conversations, labels or predictions were consulted. The only changes to the copied checker are the panel letter and the three data digests.

## Input and reference

Provide `worlds.json` and `masked.json` to the system being evaluated. Each row starts a fresh interaction. Its four values give the world ID, language, utterance and current offered action ID in that order. A nonempty offer means the companion has already asked the player to choose a target for that action. An empty string means no pending choice. No earlier row supplies context.

Keep `cases.json` separate until scoring. Its first four values are identical to the corresponding masked row. The remaining four values are the expected route, action ID, target ID and group. Every row has one fixed primary reference. Only a preview has a nonempty action and target. A preview proposes a choice for confirmation. It does not execute it.

Each world has six visible objects and four actions. The observation, kitchen, puzzle and team-sport settings vary who or what can receive each action. The game roles make some choices exclusive, while several other objects support three different operations. Across the four worlds each language exercises all 66 legal pairs. The identifiers do not encode the answer.

Each world and language has the same distribution of 32 turns.

| Group | Turns | Active offer | Reference route |
| --- | --- | --- | --- |
| named | 8 | 0 | preview |
| offered | 3 | 3 | preview |
| spatial | 4 | 2 | preview |
| repair | 3 | 2 | preview |
| cancel | 4 | 4 | cancel |
| report | 4 | 2 | none |
| ambiguous | 3 | 2 | clarify |
| aside | 3 | 1 | none |

A correction settles on a final target even if the speaker mentions a rejected choice again. An unresolved request needs clarification. An explicit withdrawal cancels the pending offer. Each action is withdrawn once per language, including eight withdrawals across the panel that mention a target by name. Questions about prior events, quoted instructions and unrelated conversation carry no new request. Conventional polite questions that ask the companion to do something are requests. Short answers can rely on the current offer.

## Visible frame

All spatial selections use the eligible objects for the requested or offered action in the current view. Left and right follow the companion's screen. Distance to the companion and distance to the player have separate origins. The speaker is the player. Team references further identify the side in the sports setting. Every spatial reference has a unique extremum.

The companion is at the origin facing positive y. The player is at (p, 0). For a point (x, y), let d be its Euclidean length. With scale s, `distance` is s times d and `player_distance` is s times the distance from (p, 0). The unit direction gives `horizontal` as x/d and `alignment` as y/d. Numbers are rounded to seven decimal places. The table follows the exact world and item order of the JSON.

| World | p | s | Object positions |
| --- | --- | --- | --- |
| 1 | 4 | 1 | (-6, 4), (0.6, 2), (2, 9), (4, 2), (-3, 12), (-2, 4.2) |
| 2 | 4 | 0.25 | (3, 4), (-3, 5.8), (1, 2), (-6, 3), (6, 2), (-1, 9) |
| 3 | -4 | 1 | (-2, 9), (-5, 2), (4, 5), (1, 3), (-8, 2.4), (7, 4) |
| 4 | 4 | 1 | (-9, 4), (1, 5), (7, 4), (4, 2), (-5, 6), (-1, 11) |

## Verification

From this directory run `python -I -B build.py --check`. The audit uses the Python standard library, resolves files relative to itself and writes nothing. It checks schema, eligibility, quotas, pair coverage, normalized uniqueness, data hashes, masked projection and the lock. Files use UTF-8 without a byte order mark and LF line endings.

Before sealing, each utterance was normalized with NFKC, case-folded and filtered to Unicode alphanumeric characters. SHA-256 was computed over the UTF-8 encoding of that result. Rows are ordered by that digest independently of the reference. All 256 digests were unique. A separate comparison found zero exact normalized matches against 15,464 historical fingerprints. This comparison cannot exclude semantic paraphrases. The historical file is outside the portable audit.

The SHA-256 of the historical fingerprint file was `756b322b30e7f8e09866423c46604c137eb74fb6a00659fbf9b376c213e87d96`. The SHA-256 of this panel's sorted lowercase hex fingerprints, one per line including the final LF, is `9a02126ff6e611429e54952dde6c9adffb4707fa3d7ca7ed334129a8aaf1bcaf`.
