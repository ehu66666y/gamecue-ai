# Run just the replacement model

[简体中文](REFERENCE.zh-CN.md) · [Developer kit](README.md) · [Beat sheet and scoring](DevKit/BEATS.md) · [Other model roles](DevKit/SWAP.md)

For a model that chooses when a character gestures, try the [12 parcel desk beats](DevKit/beats.json) against an [included Qwen2.5 0.5B replay](field/parcel-baseline.json). You can compare choices without running the old model, quantizing weights or training a new head.

1. Start a trusted [LocalStory endpoint](DevKit/local_story/README.md). From Developer, substitute the model ID and port. Use Python 3.11+ and the .NET 10 SDK. The first command issues up to 12 local requests. The second reads two reports offline.
2. In `changes.json`, `gained` counts beats that improved and `lost` counts regressions. Look first at `unwanted`, where the actor moved despite a requirement to stay still. Also review beats both models missed.
3. For your own project, keep one fixed sheet and a capture from the previous provider. Refresh that baseline when you change the preferences, time budget or probe code.

```powershell
python -I -B -S DevKit/compare_beats.py run --sheet DevKit/beats.json --port 8080 --model new-model --out candidate.json
python -I -B -S DevKit/compare_beats.py compare --sheet DevKit/beats.json --before field/parcel-baseline.json --after candidate.json --out changes.json
```

## Why inspect decisions

On these 12 teaching beats, constant stillness matched 7 times. The bundled model matched 6. It respected all 4 required pauses, missed 2 requested movements and chose 4 incorrect gestures. Reversing the choices changed 5 decisions and matched 8 preferences. The report contains both orders. The comparison uses the first one. The sample is too small to rank models, and measurements from different machines are unsuitable for speed comparisons.

Add `--order-check` to `run` to check sensitivity to option order. This doubles the maximum request count. Invalid or absent replies count separately. Preferences stay on the client. Only instructions, story markers and simulated gesture history go to the provider. The provider has no game execution callback. Check the real weights and redistribution terms before bundling a provider.
