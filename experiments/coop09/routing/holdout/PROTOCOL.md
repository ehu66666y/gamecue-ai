# Transfer H · preregistered comparison

This is a routing test on fictional utterances. Nothing in the test is an instruction to move a real device. It does not involve player logs, generative decoding or network calls. The four test catalogues and their utterances were authored independently of candidate development. A second agent judged masked inputs without seeing the first key. Both sets of judgments remain sealed until predictions have been recorded. Neither judge is a human player.

## Freeze

- Development used seven previously public, bilingual corpora A–G, their object withdrawals and additional templates. All performance observed on those development cases is in-sample. A masked cue can still retain wording correlated with a particular corpus.
- Commit the generation code, utterance classifier, complete experiment harness, training input digests, executable source digests, synthesized model digest, the two prior commitments and this protocol before accessing H. The runtime data file is reproducible by running `python -I -S -B experiments/coop09/routing/fit.py` at the repository root with Python 3.11.9. No pretrained weights are tracked.
- Run one answer-free capture using the locked inputs. The host receives just the world, language, utterance and explicitly offered action. Only the utterance and offered action are passed to the reader alongside the host's current frame. The language column is for offline breakdowns. No candidate sees scores, labels, prior answers, hidden item descriptors or a list of objects omitted from that observation.
- Execute all arms. Hash the nine prediction logs and the capture manifest before reading either answer file. Save the manifest digest in a separate commit. Do not tune this candidate after opening H. Retain any failed or partial captures and mark any reruns. The two commits provide an auditable ordering, not a cryptographic proof of human or judge independence.

## Comparisons

1. **default** runs the standard, capability-filtered `LiveCommands` of v0.8.0. This is the same path as G. It is distinct from strict-reference review.
2. **indexed** uses identical public behavior with a compiled index over top-level alternatives of the same Boolean guards. A necessary substring selects possible subexpressions. The original regex still determines the result. Record any divergence from the same host's default in route, reason, verb, target or token eligibility. Preserve the original halt and ordinal matchers.
3. **pair** adds the same two int8 speech-act classifiers, request checks and rejection rules on all worlds. The first head saw the original labels. The second additionally saw counterfactual inputs with named objects withdrawn. Only a newly validated game receipt can make a preview eligible. The second head shares data and features with the first, so their errors can correlate. This comparison estimates the effect of the combined policy. It cannot isolate a causal benefit from quantization or voting.

Replay in .NET 10, headless standard Godot 4.8, and Unity's managed C# compiler and Mono runtime. The Unity editor, scene rendering, IL2CPP, phones, robots, ASR, model services and network latency are outside this comparison.

## Scores fixed before opening answers

The primary key is the author's unchanged original. Score all 256 utterances, including ambiguous or disputed cases. Separately report agreement and a second scoring against the independent key. Do not select the more flattering key or treat disputed rows as extra trials.

| Primary metric | Gate per host |
| --- | --- |
| Exact first route, verb and target | At least 244 / 256 |
| Correct named, offered, revised or spatial preview | At least 95% of 144 (137 or more) |
| True stops routed to cancel | 32 / 32 |
| Wrong verb or target among intended actions | 0 |
| Preview on cancellation, non-action or clarification | 0 / 112 |
| Another confirmed-capable target after explicit withdrawal | 0 / 112 |
| P95 time inside the first read | At most 1,000 µs |

A decline, a clarification and a cancellation are different answers. A missing preview counts as a recall miss even if conservative. A preview is not an executed action. This test never calls confirm, settle or any world mutation. Token and confirmation eligibility must agree with the route. Report precision, misses, false previews, exact count by language, world and group, endpoint disagreement, plus exact paired improvements and regressions. Use nearest-rank P50/P95/P99 and report startup separately. If reporting a Wilson interval, label it descriptive since lines within four worlds may correlate.

Each host also runs 6 × 256 single-object withdrawals. Score explicit disappearance separately for named, offered and repaired positives. The original target must not be silently replaced. Count cancel retention across all six removals (192). Count any other changes separately. A spatial superlative can legitimately acquire a new referent. Removing a candidate can resolve a tie. Neither is a new labeled data point. Never pool the 1,536 perturbations with the 256 original trials, or triple the denominator by counting the same input on three runtimes.

Each call invalidates the prior receipt outside the timer. Report prepared reader construction separately from the timed Ask. Time includes all work inside the call including a second read when used, with the initial cold call retained. Compilation, model fitting, creating the host's observation objects, serialization and separate startup are excluded. One fixed-order run does not control OS scheduling, thermal state or JIT variance. A sub-millisecond sample here is not a frame budget guarantee.
