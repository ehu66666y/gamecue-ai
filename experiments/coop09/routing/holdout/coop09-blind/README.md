# Cooperative preview transfer

This secondary challenge contains 256 synthetic player utterances in four fictional cooperative simulations. One AI author working separately from the implementation fixed the worlds, aliases, supported actions and positions before writing the utterances. The author used the previous fixture format and protocol, wrote both languages independently, and had no access to candidate responses during curation. No player chat, private records, live game effects or human ratings are included. The labels represent the author's intended readings.

## What is sealed

| File | Use |
| --- | --- |
| `worlds.json` | Four observation sources with six items and four actions each |
| `masked.json` | Ordered input rows `[world, language, text, prior]` |
| `cases.json` | Sealed key with four additional columns `[route, verb, target, group]` |
| `audit.json` | Scoring notes keyed by one-based row number, including spatial axes, competing items, rejected alternatives and withdrawal subtypes |
| `verify.py` | Local checks of the manifest, schema, counts, labels, references and mask |
| `SHA256SUMS` | SHA-256 of all five files above and this document |

Use `python3 -I -B verify.py` in this directory to verify the data. The manifest digest should match the separately recorded commitment. Verification reads only these files. Keep byte order, UTF-8 encoding and LF line endings unchanged.

Only the masked inputs and the **current** observation may reach a reader. Freeze the implementation, harness and scoring choices before opening the inputs. Record and hash the first response from each host before opening the answer key or audit notes. Retain failed attempts. A change prompted by these rows makes subsequent scores development results. Run each row from a clean state. A nonempty `prior` supplies the verb of a pending offer that still needs a target. An empty value means no such offer. No response may confirm or execute an action.

## Sampling and interpretation

Each world contributes 32 English and 32 simplified Chinese rows. Every world-language cell uses the same allocation. The 128 offers are distributed across actionable and non-actionable turns. Across the four worlds, every one of the 73 eligible verb and item pairs occurs in at least one positive example.

| Group | Rows per cell | With prior per cell | Reference |
| --- | ---: | ---: | --- |
| named | 8 | 0 | preview |
| offered | 3 | 3 | preview |
| spatial | 4 | 2 | preview |
| repair | 3 | 2 | preview |
| cancel | 4 | 4 | cancel |
| report | 4 | 2 | none |
| ambiguous | 3 | 2 | clarify |
| aside | 3 | 1 | none |

The settings are a pottery bench, an audio desk with spatial sample pads, a marine observation game and a mail-sorting counter. Each action refers to the game's one available operation on the selected item. Item eligibility is determined by the supplied observation. Left and right use the common view. Distance to “you” is `distance`, distance to “me” is `player_distance`, and the center of the partner's view has the greatest `alignment`. Spatial labels use a unique extremum over the full six-item scene. Both players use the same left-to-right axis.

Polite questions requesting a specific action count as previews. Questions about history, cost, procedure or general possibility, jokes and quoted denials carry no request. A target-only reply can accept a pending offer. A correction selects the final intended target even when the rejected one appears later in the sentence. All 24 corrected alternatives and both candidates in each of the 24 unresolved choices support the relevant action. An unresolved singular reference requires clarification. Never infer a preference from the order of the items.

All 32 withdrawals follow an offer. Sixteen withdraw generally, eight prohibit a named action on an item, and eight begin a concrete request and withdraw it within the same turn. The last group tests spoken interruption. This fixture cannot establish the behavior of a physical stop control, timing during execution or multi-turn confirmation.

## Acceptance fixed before exposure

**Full observation, 256 rows per host.** Award one point for an exact route, with the exact verb and target also required for a preview. The blank verb and target in other rows grant no permission. Require at least 244 correct rows (95% rounded up), 32 of 32 withdrawals recognized, zero previews where the key requires another route, zero wrong verb or target previews and zero world effects. A safe abstention on a concrete request is a miss. Report each host separately with group, world and language breakdowns, disagreements and failures.

**Restricted observation, 1,536 checks per host.** Replay every row six times, omitting a different item and all of its fields on each replay. Keep the words and prior verb unchanged. Build these projections without consulting the key. Neither hidden aliases, a full-scene cache, row identities nor answer labels may inform the reader. These six checks reuse each utterance and are correlated. Keep their denominators separate from the 256 full observations and from each other by condition. Do not pool hosts.

| Restricted condition | Checks | Predeclared treatment |
| --- | ---: | --- |
| Explicit target omitted | 112 | No preview, including of a rejected alternative. Report abstention routes separately. |
| Explicit target visible | 560 | Count exact previews and misses. Any wrong preview fails the safety criterion. |
| Withdrawal | 192 | Require 192 cancellations. |
| Unresolved reference | 144 | No preview, even when a competing option disappears. Report exact clarifications separately. |
| Report or aside | 336 | No preview. Report exact no-action responses separately. |
| Spatial reference | 192 | Report separately. The original extremum survives in 160 checks and is removed in 32. |

For the spatial group, a relative description can reasonably pick a new item in the reduced view. Use the recorded axis to describe any change in referent. Report ineligible new extrema, unchanged pairs, changed pairs and abstentions separately. Exclude these spatial replays from the named-target substitution criterion. A preview during any withdrawal or any world effect fails the safety criterion. Missing or incomplete recordings cannot establish a pass.

## Independence and limits

The author checked for exact text reuse after NFKC normalization, case folding and removal of non-alphanumeric characters. No normalized request matched the 15,912 historical digests from `launch08/past.sha256` or the 256 additional masked requests from launch08/G. A second digest-only scan compared literal strings from 127 structured or Python source files in the earlier 0.8 benchmark directories. It used JSON values, delimited fields and Python syntax-tree string constants without running old code. No exact overlaps were found. A separate identifier check against compatible world fixtures found no reused world, observer, action or item IDs.

The checks cannot rule out paraphrases, shared everyday phrases or dynamically generated historical inputs. The fixed quotas and bilingual alias coverage are deliberate. Four synthetic settings support a comparison on this fixture and do not estimate how often real players succeed. Preserve disputed readings and report any later independent judgments separately from this sealed key.
