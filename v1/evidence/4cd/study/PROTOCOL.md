# GameCue assessment 4CD (panels A and B)

[简体中文](PROTOCOL.zh-CN.md) · [Role instructions](ROLES.md) · Exclusions are recorded in `deny.json` at freeze time

## Before authoring

Freeze one local Developer package, its DevKit, both language versions of the protocol and role instructions, the assessment code and the merged exclusion table. Retain the digest of freeze.json outside the study. No edits, fitting, network calls or game-specific rules after that point. A rehearsal using the two published 3O/P panels is marked separately and has no prospective standing.

Use four isolated sessions. One author supplies A with invented settings. A second author supplies B with everyday physical settings. No author may see the reader, predictions, training material, earlier examples or the other author. After screening, a third session rates A and a fourth rates B. Each sees only its public catalog and masked turns, never either key, a prediction, the other reviewer or the author’s explanation. Log any shared model family. Agreement between these sessions cannot establish agreement with people.

Each panel contains four scenes, six observed objects and four actions per scene. It has 256 openings and 96 replies with an explicit preceding request, balanced between Chinese and English. Use the published role schema. Before capture, only structural defects, unsupported vocabulary or duplicate identifiers and utterances justify author corrections. Screen scene IDs, prompts and leads using NFKC, case folding, alphanumeric filtering and SHA-256. Include all known development data. This cannot detect paraphrases. Commit all 20 author and review file digests before inference.

## Capture and custody

Run each panel separately on .NET 10, headless Godot 4.8 and Unity 2022.3’s bundled Mono outside the editor. Each of the six jobs uses a fresh process per trace. The cold trace contains 256 original reads, then the same 256 after removing each slot in turn while retaining all public names, then 96 replies without context. The separate warm trace measures 256 openings after explicit preparation. The dialogue trace repeats all 352 rows under the 16 published host lifecycles. Only masked public fields enter these processes. Commit three ordered traces and a job seal per job. Verify all six seals and commit evidence.json before opening a key or rating.

Keep every failed partial attempt. A retry is valid only for an incomplete infrastructure failure, in a new attempt directory with a recorded explanation. No replacements of complete runs, selective replays, score-driven label changes, best-of selection or combining readings. Preserve original timing and all disagreement indices. A later replay checks every non-timing output against every original row and cannot change the result.

## Acceptance

Apply the original 3O/P gates separately to each panel on each host.

- Openings require at least 244/256 exact results, at least 137/144 correct action pairs, 32/32 cancellations, no unsolicited preview, no wrong pair and no substitute after removal of a named, offered or corrected target. Evaluate all 112 target removals and report the 560 retained controls.
- Opening P95 must be at most 1,000 microseconds. Use the unrounded 244th sorted duration of the initial 256 calls, including the first. Report setup cost, first read, P50, P95, P99 and maximum. Time only local interpretation, excluding host launch, model setup and confirmation. Warm timings cannot rescue a failed cold run.
- Replies require at least 92/96 exact results, 24/24 cancellations and no unsolicited or misdirected preview. Check all 16 lifecycle guards for stale, unauthorized or repeated effects. Report unintended writes under approve-all and lost acknowledgement separately. Also surface mistaken prior proposals even if a later request cancels them.
- Require agreement across hosts on every non-timing field of every trace. Score against the authors, retain independent review disagreements and never use a reviewer to overrule a difficult case.

Only the 704 original utterances count toward the combined descriptive score for a host. Treat timing controls, removals, schedules, reruns and other hosts as correlated checks. Wilson intervals are descriptive given the author and scene clustering. This synthetic study does not measure device performance, live speech quality, sensor noise or real actuators.
