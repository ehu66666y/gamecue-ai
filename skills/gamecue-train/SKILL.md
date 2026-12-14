---
name: gamecue-train
description: "Prepare game-owned labels and train compact GameCue answer or control heads from frozen embeddings, optionally distilling reviewed teacher probabilities. 适用于游戏场景特化、软标签蒸馏和 int8 任务头训练。"
---

# Fit a GameCue specialist

Start from the developer's game actions or authored answers. Keep a stationary control fallback and stable, distinct IDs in matching order across languages. Use a new output directory for each experiment. Run these commands from the GameCue AI repository with Python 3.11+.

```sh
python tools/gamecue_fit/fit.py inspect --spec examples/fit/ferry.json
python tools/gamecue_fit/distill.py teacher-request --spec examples/fit/ferry.json --out teacher-request.json
python tools/gamecue_fit/fit.py vector-request --spec examples/fit/ferry.json --out encoder-request.json
```

Substitute the game's own validated recipe for the example. Keep training, validation and test utterances disjoint. Share the training request only with an approved teacher. The encoder request also includes validation text. Keep dialogue private by default. Verify model identity and permitted use before loading weights.

Use [the teacher and vector schemas](../../docs/ADAPTIVE-FIT.md) to check a local response. Never mark unreviewed suggestions as reviewed. If the user asked for external teacher distillation and no approved response exists, deliver the request and describe the missing data. A neighbor baseline is a separate experiment.

```sh
python tools/gamecue_fit/distill.py fit --spec examples/fit/ferry.json --vectors vectors.json --mix 0 --out baseline.json
python tools/gamecue_fit/distill.py fit --spec examples/fit/ferry.json --vectors vectors.json --teacher reviewed.json --mix 0.25 --out student.json
python tests/adaptive_fit.py
```

Student profiles retain the frozen encoder fingerprints. Report which teacher and mixing weight were used. Test the exported int8 heads with matching encoders before enabling a route. Compare baseline and student on validation data, including errors that proposed an active action. Lock the candidate before independent evaluation. Keep player confirmation, world-state checks and cancellation in the host.
