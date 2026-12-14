# Independent review protocol

This is a second AI reading of synthetic bilingual dialogue. It supplies no human judgments or observed player behavior. The only study inputs were `../coop09-blind/worlds.json` and `../coop09-blind/masked.json`. Each row is a separate exchange. The order of the rows in `judgments.json` matches the masked array exactly.

## How I read a turn

I read the whole utterance in its original language. I identify who is addressing whom, what the speaker wants at the end of the turn and how any earlier choice changed. A nonempty prior supplies an open action for which the speaker may give a target. It supplies no target or extra facts. A short answer can fill that slot. A recognizable name inside a joke, a story or a question can also be incidental.

I treat a polite question asking the partner to do a specific job as a directive. A question seeking information about a past event, current state, procedure or hypothetical outcome has a different purpose. A quoted instruction, a denial that an order was ever issued, or a self-assignment carries no new instruction for the partner. When two people divide the work, I evaluate the partner's share.

I use the catalog for the specified world only. I resolve ordinary names, descriptions and pronouns against all items. The partner's proximity uses `distance`, the speaker's proximity uses `player_distance`, left and right use the extremes of `horizontal`, and a straight-ahead reference uses the highest `alignment`. I check the selected item's allowed verbs. I do not guess a missing color, order history, deadline, name or target from an item's array position or incidental closeness.

## Choosing an outcome

- `preview` means one final request resolves to one eligible action and one item. A clear replacement supersedes the retracted choice, including when an earlier verb carries forward.
- `cancel` means the speaker withdraws, stops or postpones a job and offers no replacement. This includes abandoning an instruction issued earlier in the same turn.
- `clarify` means the request or attempted answer still needs information. If two matching items remain, I preserve the uncertainty even when the speaker seems in a hurry.
- `none` means no request for this partner remains to interpret. A factual inquiry, joke or reported speech can belong here even with an open prior.

The five fields are route, verb ID, item ID, confidence and a short reason in my own words. Only previews carry IDs. I use `clear` when the communicative intent supports a stable route. An explicitly unresolved choice can be a clear need for clarification. I use `disputed` when a second reading could reasonably change the route or the chosen item, and record my preferred judgment and the reason for doubt. Confidence describes my own assessment. There was no vote or adjudication.

## Isolation and checking

I made all decisions by reading the material. No utterance, game action, supplied script or model under test was executed. I reread the decisions grouped by item and reviewed which choice survived each correction. I then checked the transcriptions against the catalog and the original row order. The local checker tests structure and eligibility, recalculates positional choices and checks the presence of selected names or supplied context for this fixed sample. These checks can catch a copied ID in the wrong row. Semantic judgments remain my own.

The SHA-256 manifest binds both input files, this protocol, the ordered judgments and the reviewer-authored check. Run `python -I -S -B check_key.py` in this directory to verify the sealed bytes.
