# Transfer I · a fresh test after inspecting H

We saw the H errors before building this variant. H is now development data for this candidate, including the conversational cues, reverse corrections, spatial language and missing-object traps that motivated the changes. The H reader and its original scores remain frozen. Neither the classifier weights nor the v0.8.0 SDK changed.

## Order of operations

1. An isolated author creates four new six-object worlds and 256 synthetic English and Chinese utterances. A second isolated rater sees only the four public scenes, the four fields of each prompt and the routing definitions. Both commit to their files with SHA-256. Neither rater runs a candidate. Independent AI judgments can still share biases. There are no human player logs here.
2. Before the experimenter reads either the I inputs or labels, commit this protocol, the supplied file commitments, all inference source digests, the fixed two-head model digest and the harness. Training remains A–G. The guard index uses only A–G for cost estimates. No term is taken from I.
3. One answer-free run. Read only `worlds.json` and `masked.json`. Each engine receives the ordinary world, turn text and offered verb. No group, gold label, scoring data, removed item list or unobserved object is supplied to the reader. Commit every prediction log and a capture digest before opening either answer key. Preserve failures and explain any repeats. The commit sequence is an audit trail, not proof against a malicious author.
4. Score the unchanged author's key first, separately score the second key, and list all disagreements. Do not drop disputed rows. Do not alter the candidate or promote it based on development scores. If the data or key format differs from the H shape, report the difference and use observed denominators. Do not select a favorable subgroup or weight.

## Four policies, one set of scenes

- **default** uses v0.8.0 LiveCommands with permission filtering.
- **indexed** runs the same host reader with the alternative-level index. Compare every recorded decision field and report discrepancies.
- **pair** is the H reader, with the same local int8 speech-act heads and host rechecks.
- **intent** adds explicit tests for negative, informational, uncertain and amended turns, distinguishes stated assignments from alternatives, extends the host's existing spatial vocabulary, and indexes the checks by necessary literals. It never overrides a host cancellation or creates a confirmation token. A reread can only request another preview from the host. The heads share features and training data. This is a comparison of whole policies, not a causal claim about the number of models, indexing or quantization.

The primary endpoint is an exact first route, verb and target on all 256 utterances. Use the H gates again on **every** runtime. Require at least 244 correct, at least 95% recall on intended actions, all true cancellations routed to cancel, zero wrong verb or target on action requests, zero previews on non-actions, zero substitute previews on explicit disappearance and at most 1,000 microseconds P95. Compare fixed and regressed rows against both default and pair. Count premature stops, misses and harmful previews separately. A proposed action is never executed by this test.

For each prompt, also withdraw one of six visible objects at a time. These 1,536 correlated perturbations test sensitivity to missing observations. Explicit disappearance covers named, offered and repaired requests. Report retained stops, wrong substitutions and other movements separately. An order by position can have a different legitimate referent after withdrawal. A tie can disappear. These cases have no new independent human label.

Each run records first-read latency including any second read. Retain the first cold call in nearest-rank P50, P95 and P99. Report initialization separately. Exclude fitting, compilation, building sensor frames, serializing, rendering and model services. The order is fixed. One machine cannot characterize scheduling variance, network delay or real devices. Unity denotes its managed compiler and Mono runtime. The three runtime results are the same prompts, never 768 independent tests.

The bundled asset and all educational scenes are intentionally small examples. This controlled vocabulary experiment cannot establish correctness on unconstrained dialogue, large inventories, new environments or physical devices. Use independent, project-specific words, aliases, actions, actor counts, observation budgets and safety checks before deployment.
