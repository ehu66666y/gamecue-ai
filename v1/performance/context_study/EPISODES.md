# A4 · Does an observation six seconds earlier help?

[中文](EPISODES.zh-CN.md) · [A3 results](../../evidence/acting/TRANSFER.md) · [Episode format](episode_form.py) · [Run and verify](episodes.py)

In A3 the actor often made the same choice in both situations. During development, ranking the two versions by the difference in their scores looked promising. That comparison had access to both sides of the test. A4 uses new scenes and gives the actor only its past and current perceptions. Every episode starts with a fresh actor.

## Episodes and chronology

1. Freeze the method, kit, Godot binary, Windows CPU worker, models and exclusion list before writing 64 bilingual episodes. Keep the actor, setting and purpose of the line constant within each episode. In 16 episodes only plot changes, in 16 only an observation, in 16 only tone and in 16 more than one factor. Exclude markers used by the three earlier studies.
2. The writer imagines the actor delivering the same line at both points in time and labels the preferred performance for each. Within each group of 16, four episodes each call for stillness twice, emphasis twice, a shift to emphasis or a shift to stillness. Another AI from the same family reviews shuffled, renumbered descriptions without the first ballot. Keep disagreements. There are no human players in this study.
3. **Score only the second instant.** The first is a silent `witness` call with no performance receipt or worker request. Six seconds later `begin_cue` nominates only `index_raise`. No answer, vignette, row ID or group label enters the prompt. IDs only align the output rows. Compilation sees unique markers per channel with underscores turned into spaces.
4. The six seconds are simulated. The background worker runs on the actual machine. Measure submission until control returns in microseconds and time to observed reply in milliseconds, polling about every two milliseconds. Submission excludes loading, table building and the earlier observation. A nonzero weight 80 ms into the gesture counts as a visible pose. All effects are cosmetic.

## Decision rule fixed in advance

`absolute` uses GCVM2 and `change` uses GCVM3. Their markers and absolute votes must match exactly. Only the latter can use the difference between consecutive eligible observations. Both actors experience the same earlier event. It is already outside the five-second window used for current observations. Model instructions, permissions and timing budgets stay fixed.

Use the locked Q8_0 encoders, the same reference phrases and four CPU threads. The primary comparison uses English BGE Small and Nomic v1.5. A second group adds Chinese BGE Small and reverses the run order. A third uses Qwen3 Embedding 0.6B alone. Every group uses Qwen2.5 0.5B in the background. Start a new process for each run and compare the habit-only control on all non-timing fields.

The primary comparison succeeds only if all of these hold.

- More current decisions match the writer without increasing extra lifts.
- Matches on the 32 episodes with unchanged preferences do not decrease.
- Matches to the second rater’s current preferences do not decrease.
- Both primary runs receive all replies.

Also report results per factor, missed lifts, other poses and changes in both directions. All six runs share 64 episodes. They cannot be counted as 384 independent observations. Deliberately balanced synthetic material does not estimate player preference or the natural frequency of gestures.

## Recompute

Run `episodes.py freeze`, `writer`, `seal`, `run` and `verify` in order. Pass `--study` to each step. Save each digest externally and use it for the next `--pin`. Freeze, seal and run require `--developer`, `--engine`, `--story` and `--runtime`. Seal also requires `--state`, `--transfer` and `--cache`. The final step needs only Python 3.11+ to check the pinned inputs and recompute the summary from all run records.
