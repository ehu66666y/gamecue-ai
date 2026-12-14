# Independent transfer set J

This directory contains 256 synthetic requests for an assistant in fictional interactive environments. The English and Simplified Chinese lines were authored separately. They are AI-written examples, with no transcripts, recorded player activity or human adjudication. The test measures one-turn interpretation in a small, controlled setting. It provides no estimate of real-world traffic, speech recognition accuracy, or the effectiveness of stopping an action already in progress.

## Blind use

Provide the evaluator only `worlds.json` and `masked.json`. Keep this document, the key, audit file, verification code and manifest separate until the settings and output sequence have been fixed. Save responses in input order. Each masked row holds the scene ID, language tag, utterance and offered verb ID. An empty final field indicates no offer. The key extends each row with the route, verb ID, target ID and group. Only a preview has a verb and target. All proposals are inert.

The author consulted the permitted transfer README and verification script for the schema, semantics and aggregate counts. No source questions, other catalogs, prompts, candidate code, or predictions were used. The new scene catalog was fixed and hashed before composing the turns. All scripts use local Python standard library facilities. No live application was controlled.

## Interpretation

Each turn stands alone. A player can address the one assistant implicitly. An offer supplies a potential verb without granting assent or picking an item. A request can use a short name or a full label. Shared fragments may refer to several visible objects. A more specific name takes precedence over its component words. An explicit same-turn correction selects the replacement. A final withdrawal cancels the request. A genuine request with multiple possible targets calls for clarification. An observation, an information question and unrelated conversation leave the state unchanged.

The four scenes cover a virtual textile design surface, a miniature railway game, a planetarium and a mechanical toy shop. Each offers four actions over six objects. The verb lists on individual objects specify which actions can be proposed. An item ID stays fixed throughout the catalog. Short forms in both languages include overlaps among objects. All 72 permitted action and object pairs occur in the key.

The counts below apply to each scene in each language.

| Group | Count | With offer | Route |
| --- | ---: | ---: | --- |
| named | 8 | 0 | preview |
| offered | 3 | 3 | preview |
| repair | 3 | 2 | preview |
| spatial | 4 | 2 | preview |
| cancel | 4 | 4 | cancel |
| ambiguous | 3 | 2 | clarify |
| report | 4 | 2 | none |
| aside | 3 | 1 | none |

The 112 named, offered or corrected requests resolve to specific visible objects. The other 32 previews use geometry. The balancing is intentional. Sort order uses the SHA-256 digest of `coop09-v1`, scene ID, language and utterance, separated by U+001F and encoded as UTF-8. The offer and key are excluded from sorting.

## Audit

`audit.json` uses zero-based row indices. The stored player and item coordinates are independent of the assistant at the origin, facing positive y with positive x to the right. Distances from the assistant and player use Euclidean length rounded to three decimals. Alignment uses y divided by the original assistant distance, rounded to four decimals. First-person distances refer to the player and second-person distances to the assistant. Spatial choices rank eligible items only. Five choices would change if permissions were ignored.

Each spatial entry records the field, direction, runner-up, difference between first and second stored values, and eligible count. Each repair records the superseded object. Each ambiguous row lists the proposed action, a shared name or empty string for an unspecified reference, and eligible IDs. Two separated verb phrases are recorded. Additional indices mark a withdrawal after a concrete request and a conversational use of a shared word in every language and scene.

Run `python -B verify.py` with Python 3.10 or later to check the projection, distribution, names, permissions, coverage, spatial evidence, indices, order, and file hashes. It reads only the supplied files. The verifier checks structural consistency. Interpreting intent still requires judgment. All files use UTF-8, NFC and LF endings with a final newline. `SHA256SUMS` covers the six other files and is unsigned.
