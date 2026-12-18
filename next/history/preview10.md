# First transfer trial for preview 10

[简体中文](preview10.zh-CN.md) · [Evidence](../transfer/3ab) · [Current study](../TESTING.md)

**676 of 704 decisions matched the original labels (96.02%). The build missed its release criteria.** In a household move, a player remarked that moving the speaker takes two people. Because the host had offered a carry action, the reader proposed carrying the speaker. With indiscriminate confirmation that led to one incorrect simulated effect. The passive host executed nothing. A separate reply asking to give a previous request a miss failed to register as a cancellation.

![Matched openings and follow-ups and opening P95 in milliseconds](preview10-en.svg)

| First capture | Set 3A | Set 3B |
| --- | ---: | ---: |
| Opening | 239/256 | 250/256 |
| Requested opening pairs | 131/144 | 139/144 |
| Follow-up | 92/96 | 95/96 |
| Cancellations across both stages | 55/56 | 56/56 |
| Unrequested previews | 0 | 1 |
| Wrong effect under universal approval | 0/177 | 1/187 |
| Substituted after a unique target disappeared | 0/112 | 0/112 |

On the same inputs, preview 9 matched 673/704 with two unsolicited suggestions. Preview 10 matched 363/384 requested pairs, misdirected none and unnecessarily stopped ten times. The two groups have four scenes each. Three ports, 16 host schedules and six removals per scene are repeated checks of these decisions. The charts include the first read and exclude loading. One millisecond applies only to the opening P95. It does not include a language model, rendering or navigation.

The two authors and two reviewers used separate AI contexts of the same model family. Reviews agreed on these labels. This is synthetic transfer evidence, with no human-playtest guarantee. Read the [opening cases](../transfer/3ab/B/sealed/cases.json), [gates, mistakes and timings](../transfer/3ab/results.json) and [paired controls](../transfer/3ab/paired.json). The `prior_head` control uses the same policy with indexing disabled. All conditions shared the weights. Every later change treats both sets as development data. From the repository root run `python -I -B -S -X utf8 next/verify.py` to recount the original predictions.
