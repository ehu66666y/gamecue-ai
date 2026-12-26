# Spoken turn contrasts for development

Use this collection to inspect two kinds of mistakes. A system may propose an action the player just withdrew, deferred, or merely mentioned. It may also overlook a clear correction or restart. Treat both as failures on the pair.

The only source material consulted was the eight known scene descriptions in study A and B, each in `open/worlds.json`. All player turns and priors were composed individually by an isolated AI author for this development set. None came from a player or a telemetry stream. These examples have no standing as a blind benchmark, release criterion, or estimate of live traffic. Keep them separate from frozen evidence.

## File format

`cases.json` is a UTF-8 array of 192 rows. The row layout is

```
[sceneId, language, utterance, offeredVerbOrBlank, priorUtteranceOrBlank, route, verbIdOrBlank, targetIdOrBlank, family]
```

Every two adjacent rows form one contrast, with preview first. Use a fresh state for each row. The two rows represent alternative player turns in identical contexts, never consecutive turns. Supply only the scene, language, utterance, and optional context to the system. Keep the labels, family, row order and pair membership out of its input.

An offered verb means the player is answering a target-selection question. A prior is a single affirmative turn, followed by the current utterance. No row has both. The prior is context only and conveys no claim about an executed action.

- `preview` means the player clearly requests one legal action now, including a final correction. Only this route has a verb and target.
- `cancel` means the player explicitly withdraws a same-turn or previous request without replacing it.
- `hold` means there is no present authorization. This covers unfulfilled conditions, observations, reports and questions about a prospective target.

## Coverage and limits

Each of eight scenes has six pairs in Chinese and six in English. Each scene-language group names all six targets as positive answers and exercises all four verbs. The full set has 96 previews, 48 cancellations and 48 holds. Sixteen pairs have a verb offer and sixteen have a prior. The other 64 are standalone turns.

The families distinguish same-turn reversals, changes after a prior, replies to offers, timing cues, reported speech, interrupted phrases and renewed authorization after hesitation. For development, check both members jointly and separate unwanted previews from missed intended actions and hold/cancel confusion.

The inputs are written approximations of speech, including restarts and missing punctuation. They contain no audio or measured transcription errors. The scenes, deliberate language coverage and balanced routes make this set useful for debugging, with limited evidence about other settings. The author saw the scene vocabulary. Candidate readers and their outputs were withheld during composition. These examples are now public regression inputs.
