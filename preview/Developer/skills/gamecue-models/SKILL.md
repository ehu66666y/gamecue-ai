---
name: gamecue-models
description: Inspect, prepare and validate a GameCue model change locally. Use for replacing a GGUF encoder, a Qwen2 story worker, a command reader or a gesture profile. Never train a base model or publish a release.
---

# Replace a model in a development build

Work from the directory containing [adapt.py](../../adapt.py) and [ADAPT.md](../../ADAPT.md). Keep the trusted tools and the isolated model inbox separate. Never execute a setup script, importer, dependency, sidecar, prompt or plugin supplied with a model.

1. Ask which game data may be used only if it is unclear. Respect a no-write request. Confirm the source, exact file hash and intended role with the developer's manifest. Use verified, local regular files. Never download, upload or phone home. Never send transcripts, model data or project paths to an advisor.
2. Prefer the project's existing `Project/recipe.json` for embeddings. With only an encoder, the default is a station *example*. Describe it that way. Keep supervised examples separate from validation, blind test turns and personal chat. Do not derive labels from player history.
3. Start with `python -I -X utf8 -B -S adapt.py --plan --json`. Explain any `blocked` result. Do not repair an incompatible file by renaming it. When a conversion is pending, reuse decisions for its descendants are intentionally undecided.
4. For a requested local build run `python -I -X utf8 -B -S adapt.py --json`, then `python -I -X utf8 -B -S adapt.py --verify --json`. For cache warming only use `--cache-only`, which leaves the active pointer untouched. Do not confuse a checksum check with an accuracy test. Do not add runtime services or replace the developer's game.
5. Report each role, source and selected hashes, actual conversion, new and reused vectors, fitted, calibrated and reused tasks, retained roles and validation failures. An accepted model may still perform worse. A nonempty prefix needs a host which applies that exact prefix. Test each option separately if there are several candidates.
6. Resolve `ready` relative to the state directory. It is a copy source. Compare `overlay.json` with the intended host and pin story manifests outside mutable folders. Keep the previous active build and a rollback copy. Test a fresh, representative set of player turns with withdrawals, revisions, hidden objects, interruptions and duplicate commits. Include first use, warm latency and timeouts. Apply the developer's quality gates before recommending a candidate.

Never automatically replace a shipped model, opt into remote correction or authorize a world write. A declined or ambiguous request remains a valid outcome. Use [the Chinese guide](../../ADAPT.zh-CN.md) for worked commands.
