# Independent bilingual review I

This is one AI reader's assessment of 256 short exchanges under the v0.8 preview task. The scene descriptions and utterances came exclusively from `../coop09-independent/worlds.json` and `../coop09-independent/masked.json`. I consulted `../coop09-keycheck/Protocol.md` for the meanings of the labels. I had no answer key, model outputs or other judgments. I read the turns in their given order without targeting a label distribution.

## Reading a turn

I considered each row separately and interpreted the complete utterance in its original language. A nonempty prior indicates an action awaiting a target, with no other conversational history. A reply may choose that target with just a name or a relative description. I distinguished a choice from a report about a current state, a past event or an unrelated topic. I counted a polite question as a request when it asks the partner to perform the job. I resolved corrections before choosing a route. The last item mentioned can be the one the speaker asks to leave alone.

I matched names, contextual descriptions and references only within the specified world. I used `distance` for proximity to the partner and `player_distance` for proximity to the speaker. The extremes of `horizontal` locate the leftmost and rightmost items. The highest `alignment` locates the item under the partner's aim. An explicit restriction to eligible items narrows the comparison before I evaluate position. For a request limited to allies in range of a given ability I used the item's listed permissions as the available evidence of eligibility. I assumed no extra range threshold, playback state, inventory history or prior selection.

## Labels

Each ordered row contains five strings, [route, verb, target, status, reason]. The verb and target fields are empty for every route except `preview`.

- `preview` requires a settled instruction to the partner with a single identifiable action and target that the scene currently permits.
- `clarify` marks a request or attempted selection with a missing or unresolved choice.
- `cancel` covers a withdrawal, stop or postponement without a replacement. A clear replacement keeps any verb that still applies.
- `none` covers utterances that give the partner no task or withdrawal to handle.

I used `clear` for a stable route, including a clear need for clarification. I used `disputed` where a plausible alternative reading would change the outcome. Each row records my preferred judgment and the basis for it. Without tone of voice or richer preceding dialogue, implied requests can be particularly hard to distinguish from observations.

## Checks and use

I checked row order, field shapes, allowed IDs, target permissions and positional comparisons. I also checked names and re-read corrections and non-preview choices. The checks guard against transcription mistakes. Semantic decisions are my own.

Join to the masked input by array index, preserving every row. For agreement, compare route first and the exact (route, verb, target) tuple separately. Show all-row results along with clear-only results and their denominators, and retain disputed rows for review. If combining raters, record disagreement before adjudication. This is a single AI reading of constructed dialogue with a shared labeling convention. It cannot establish human agreement, player behavior or runtime safety. The local SHA-256 manifest covers the ordered judgments and this protocol.
