# Bilingual intent review J

I read the masked turns in their supplied order. Each turn stands on its own. My scene and dialogue inputs were `worlds.json` and `masked.json` in `.artifacts/coop09-last/`. I used the reviewer protocol in `experiments/coop09/intent/holdout/reviewer/` for the label definitions. I had no answer key, model predictions or other ratings. I made the semantic decisions without a target distribution.

## Decision rule

I read each English or Chinese utterance through its final clause. A correction may keep the original action and change its object. I treated a polite request to do something as an instruction. A pending offer supplies the action when the speaker replies with a choice. A report that the speaker already did something does not by itself choose an object or withdraw a request.

I used the following routes.

- `preview` means the partner has a single supported action on an identifiable item.
- `clarify` means the speaker wants the partner to act but the instruction lacks a resolved choice.
- `cancel` means the speaker calls off or postpones the action without a replacement.
- `none` means there is no request to act or stop. This includes observations and questions that seek information.

For relative descriptions I used `distance` from the partner, `player_distance` from the speaker, the low and high ends of `horizontal` for left and right, and the highest `alignment` for straight ahead. When the speaker restricted the choice to items that allowed the action, I applied that restriction before comparing positions. I inferred no pointing gesture or earlier selection.

## Format and limits

Each row of `judgments.json` matches the same array position in the input. The fields are route, verb ID, item ID, status and reason. Only previews carry IDs. A clear need for clarification counts as `clear`. I reserved `disputed` for a credible competing interpretation that would change the decision under the supplied rules.

I reread choices against the masked text and checked row structure, scene membership, verb permissions and spatial rankings. The checks can catch transcription errors. They cannot determine conversational intent. These judgments reflect one AI reader's interpretation of written exchanges without voice, gestures or additional dialogue. They provide no evidence of human agreement or behavior in a live session.
