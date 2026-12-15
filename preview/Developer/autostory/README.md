# Import a local story model

[简体中文](README.zh-CN.md) · [Story worker](../DevKit/stage/README.md) · [Local service](../DevKit/local_story/README.md)

Put one trusted GGUF in a separate models folder. Keep the kit, the original Windows x64 player’s `GameCueStory` folder and the new output outside that folder. Use Python 3.11+ with isolated imports. The importer reads model data only. It never installs components, trains, contacts a service or runs files from the drop folder.

| Decision | Meaning |
| --- | --- |
| `reuse` | An exact SHA-256 match reuses the original worker and manifest even if you renamed the file. |
| `adapt` | A candidate matches the checked Qwen2 chat profile. The Windows kit needs its own pinned `StoryAdapter.exe`. The importer builds and probes a new folder. |
| `adapter_required` | Use a compatible local service or write an adapter for that model. A different tokenizer, chat format or architecture needs a separate compatibility check. An encoder cannot generate story advice. |

The adapter accepts one little-endian GGUF v3 up to 4 GiB with the bundled Qwen2.5 Instruct chat template and exact tokenizer, at least 2,048 context tokens, and a supported dense tensor layout. Split files, LoRA adapters and other chat families are outside this profile. The check uses metadata and bytes, never a filename guess. Treat unfamiliar weights as untrusted until you can verify their source. A child process is not a sandbox.

## Python API

Load `autostory.py` from the verified kit as `story`. The parent directory of `output` must exist. The destination must be new.

```python
plan = story.inspect_story(model)
if plan["action"] in ("reuse", "adapt"):
    build = story.prepare_story(model, runtime, output, expected_sha256=plan["modelSha256"])
    story.verify_story(output, expected_manifest_sha256=build["manifestSha256"])
```

Use `autostory/StoryAdapter.exe` from the complete Windows developer kit. The original runtime provides the checksum manifest, CPU libraries and notices. The selected GGUF supplies the model data. The lightweight kit includes adapter sources only.

Publication requires a real CPU startup within 15 s, two bounded synthetic replies within 3.5 s each and a cancellation acknowledgement. Failure discards the staged folder. Both replies may legitimately choose stillness. Compare the decisions on your own scenes before releasing. No protocol check measures artistic quality.

## Deploy

Copy the complete new folder. Use the existing Godot `worker.start(directory, worker_sha256)` or Unity `Worker.Start(directory, workerSha256)` API. The adapter checks its pinned DLLs and compares the exact size and SHA-256 of `assets/story.gguf` with the fixed 81-byte `StoryModel.sha256` record. Keep `manifestSha256` in a trusted external build record and verify the installed folder against it. The executable hash alone cannot detect joint replacement of the model and its record. Review the replacement model’s license and required notices before sharing.

## Source checks

Run `python -I -B -S adapt.py --plan` in the full kit before following the [model guide](../ADAPT.md). The measured variant changed name metadata only and retained the original tensors.
