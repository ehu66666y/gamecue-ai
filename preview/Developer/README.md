# GameCue AI 0.9.5 · Early test of 1.0

**This is an early test build. A more complete 1.0 release will follow.** Use a test project and keep action confirmation enabled.

[简体中文](README.zh-CN.md) · [Prepare a model](ADAPT.md) · [Model skill](skills/gamecue-models/SKILL.md) · [Browse by feature](DevKit/README.md) · [Integration skill](skills/gamecue-field/SKILL.md) · [Evaluate your own scenes](field/README.md) · [Test only the new model](REFERENCE.md) · [Check new vocabulary](CATALOG.md)

**First local model swap**　Extract the full Windows x64 developer kit. With Python 3.11+ available, place trusted single-file models in `Models` and run `adapt.cmd`. Inspect the changes, then follow the [guide](ADAPT.md) to copy the candidate to a test project. Reader and motion checks also need the .NET 10 SDK. The smaller kit omits native tools. The sample labels test the pipeline until you supply your own examples.

## What are you bringing to the project?

| Starting point | First experiment |
| --- | --- |
| An existing character | Import a copy of `DevKit/Godot` into Godot 4.8 or use the runtime and one sample from `DevKit/CSharp` in Unity 2022.3. Try a reversible action at the [mixing desk](DevKit/mixing/README.md). |
| A different model | Use the [swap checklist](DevKit/SWAP.md) to test a local story endpoint or motion profile. The reader replay uses the shipped classifier. A custom classifier, retrieval encoder or external reviewer needs separate evaluation. |
| Local expressions and a new map | Adapt the [32 first turns](field/collection.json) or [87 exchanges](field/episodes.json). [Separate labels, inference and scoring](field/README.md) to test unfamiliar phrasing. |
| A character with a recurring mannerism | Open the [lantern shop](DevKit/acting/README.md). Try a manual performance, then opt in to background advice. Manage memory in your save separately from model weights. |

The small scenes explain how to wire the components. Measure quality in your own levels. Limit observations to what the actor can perceive, test ties, disappearance, occlusion and interruption, and measure the cost under load. Physical devices require independent controllers and safeguards.

Keep the original intact and give the editor a working copy. `SHA256SUMS.txt` covers this folder. `DevKit/SHA256SUMS.txt` covers just the SDK. This kit contains no generative model or API keys. The story probe sends test cues to a model service only when you explicitly select one.

LSM · Ehu Dynamics · [Apache-2.0](DevKit/LICENSE) · [Notices and AI assistance](DevKit/NOTICE)
