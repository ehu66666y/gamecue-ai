# GameCue AI

**[简体中文](README.zh-CN.md)** · [v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.1) · [![Build and verify](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [Apache-2.0](LICENSE) · [LSM](https://github.com/ehu66666y)

[![GameCue AI · Offline NPC dialogue and character habits](docs/brand/cover-en.jpg)](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip)

**You glance back, arms full of boxes. Mei tilts her umbrella your way.** Would she do it with her hands full? What if she never saw you?

GameCue AI connects local models to NPC dialogue, perception and animation. Start with authored lines and poses. Add a classifier, retrieval or a language model where it helps. Your game decides what each character can see, which actions are allowed and when to interrupt.

I work on GameCue AI in my spare time and will keep updating it as often as I can. — LSM

**[Offline browser playground](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip) · [Godot 4.8 add-on](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-Store-0.6.1.zip) · [Inside the 110-turn experiment](docs/experiments/110-turns.md) · [Discussions](https://github.com/ehu66666y/gamecue-ai/discussions)**

**[Agent integration Skill](skills/gamecue-integrate/SKILL.md) · [10 minutes with Godot](docs/GODOT-QUICKSTART.md) · [Unity / C#](packages/com.lsm.gameai/README.md) · [Play on Windows](#downloads) · [Benchmarks](#benchmarks)**

### 0.7 development · Try a change of mind

In this checkout, open `godot/project.godot` in Godot 4.8, press **F5**, ask for an umbrella and say “Red, wait, switch to blue”. Inspect the blue preview before confirming. **F8** saves the input and scene locally for [GameCue Studio](docs/STUDIO.md). The downloads above still point to **0.6.1**.

[Use the planner](docs/ADAPTIVE.md) · [Train](skills/gamecue-train/SKILL.md) · [Optimize](skills/gamecue-optimize/SKILL.md) · [Debug](skills/gamecue-debug/SKILL.md) · [Test](skills/gamecue-benchmark/SKILL.md) · [Character](skills/gamecue-character/SKILL.md) · [Package](skills/gamecue-package/SKILL.md)

**Unity developers** can now open **Tools → GameCue AI → Studio** and create the same two-umbrella test in a new scene. Compare two interpretations before pressing Play. The [Unity quick start](packages/com.lsm.gameai/README.md) covers the managed package and a Windows x64 kit with a separate native plugin. The compiler and embedded Mono tests passed. Editor Play and exported Unity games remain unverified.

**When is a second model worth it?** In Rain House, enable **Clause scope · beta**. Try changing “the one near me” to “the one near you”. The host supplies the distances. A switch cancels the old preview. Standard stays the default.

On **320 new synthetic follow-ups in Godot**, BGE alone and BGE plus Qwen each matched 220. The lighter kit produced **12 wrong previews versus 17**. Only 14 turns per model tier needed a worker. Their P95 waits were **17.53 and 56.33 ms**. Both missed 10 of 64 withdrawals. Require confirmation and keep Stop available.

[Fourth study and raw data](docs/SCOPE.md) · [Third study and caching](docs/RESPONSIVE.md) · [Second study](docs/REFINEMENT.md) · [Train the profile](docs/TURN-MODEL.md) · [First 1,024 cases](docs/ADAPTIVE.md#evidence)

![Three policies and three model configurations on the same fourth set](docs/scope.svg)

| What are you building? | Start here | Check before shipping |
| --- | --- | --- |
| A local NPC conversation | [First scene](#your-first-godot-scene) | Remove the model and confirm that the fallback line still appears |
| A companion who uses visible objects | [Live targets and receipts](docs/INTERACTIONS.md) | Swap two objects and repeat the same request |
| A task-specific model on a tight deadline | [Fit and calibrate](docs/SPECIALIZATION.md) | Compare incorrect proposals, missed commands, latency and bundle size |
| A distinct reaction style for each character | [Motion](docs/MOTION.md) · [Behavior heads](docs/BEHAVIOR.md) · [Portable skills](docs/CUEPACK.md) | Interrupt and repeat gestures without replaying an action |
| A crowd that reacts to sound and weather | [Rain Market](docs/CROWD.md) | Measure script work separately from rendering and frame pacing |
| An acceptance test for a different model | [Paired cases](benchmarks/results/2026-12-13-field/trials.csv) · [Method](docs/SESSION.md) | Check proposals against the actual game state after each turn |

### Let a coding agent integrate the first scene

**[Open gamecue-integrate](skills/gamecue-integrate/SKILL.md) · [Download Fit with the Skill](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Fit-0.6.1.zip)**

In a client with this Skill installed, invoke `$gamecue-integrate`. For other agents and harnesses, give the agent the checkout or unpacked Fit directory and this instruction.

> Follow `skills/gamecue-integrate/SKILL.md` to connect one NPC to a local dialogue scene. Keep existing input, scene transitions and player interrupts. Test a change of mind, a scene switch and an unavailable model. Report the files changed and the commands to reproduce the result. Leave media generation off. Do not fetch weights or write credentials.

## One habit, three reactions

Extract the [offline playground](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip), open `index.html` and select **Character habits**. To edit it, open `habits/habits.tscn` in the [Godot demo](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-demo-0.6.1.zip) and press F6.

| Try this | Watch Mei |
| --- | --- |
| Keep **Looks back** selected. Switch from Caring to Friendly or Reserved | The same cue can produce a tilted umbrella, a nod or just a glance |
| Try **Pauses** and **Rapid pair** | A glance alone is weak evidence. Compare the score against the decision threshold |
| Occupy her hands, then block the view | Busy hands veto a gesture. With no view, the classifier never runs |
| Interrupt a gesture or replay immediately | Interrupt resets the pose. A five-second cooldown limits repeated prompts. Changing a setting starts a fresh trial |

![Rain at Pier 7 with a visitor carrying a crate, a companion holding an umbrella and live controls for cues, habits and visibility.](docs/brand/habit-en.png)

**An open-world animation hook can run on events.** Given up to three seconds of visible cues, a [26-feature int8 classifier](docs/BEHAVIOR.md) scores whether to offer help. The score is a decision value, not a probability. The developer supplies [motion curves](docs/MOTION.md). The game blends the pose each frame. Map the same cue to a glance, nod or umbrella grip in your own animation system.

**Deciding when to help and which umbrella to pick are separate tests.** In **Morning Rain**, ask for an umbrella, ask about breakfast, then choose the nearer umbrella. Swap their positions before confirming. The game rejects the stale choice. That scene uses authored lines and geometry. For less direct wording like “whichever is easiest to reach”, the Windows Review build uses a language model to rank constrained interpretations.

[Scene source](https://github.com/ehu66666y/gamecue-ai/tree/v0.6.1/examples/habits) · [Action receipts](docs/INTERACTIONS.md) · [Rebuild the playground](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/docs/PLAYGROUND.md)

An embodied simulator can provide observations, execute approved proposals and return outcomes. These are Godot examples. Performance inside a shipping open-world title, physical robot control and hardware safety remain untested.

## From a sentence to an action

Ask Mei to bring an umbrella. There are two. Ask about breakfast before picking one, then say “Closest to you”. The first request needs an inventory of reachable objects, the aside needs an approved fact and the last sentence needs the current positions of the two candidates. Changing the room layout changes which color wins.

![Game-provided observations flow through direct matching, retrieval or optional semantic review. The engine validates actions and records outcomes.](docs/figures/architecture-en.svg)

| Stage | Implementation | What the game controls |
| --- | --- | --- |
| Observe | [Smart objects](godot/addons/gamecue_ai/smart_object.gd) expose generation IDs, capabilities and positions | Visibility, availability, ownership and the set of legal verbs |
| Resolve | [Spatial choice](godot/addons/gamecue_ai/spatial_choice.gd) compares live 3D positions. The room asks for clarification within a two-pixel tie margin | Anchor and distance metric. Straight-line distance alone cannot establish reachability |
| Interpret | [Retrieval](godot/addons/gamecue_ai/client.gd) shortlists facts or items. The optional [reader](godot/addons/gamecue_ai/local_reader.gd) ranks two meanings of an indirect request | Candidate list, minimum score gap, timeout and fallback |
| Remember a turn | [Companion session](godot/demo/companion_session.gd) separates asides from the open offer | New input, scene changes, save loads and stale selections |
| Act | [Interaction lifecycle](godot/addons/gamecue_ai/interaction.gd) separates proposals, confirmation, execution and settlement | Recheck the object and path. Report a locked case, wet wood or a crate based on a real failed attempt |
| Recall | [Per-actor journal](godot/addons/gamecue_ai/actor_journal.gd) holds 16 or 32 witnessed events. Retrieval can rank permitted memories | Scope, visibility, lifetime and save version. Side conversations do not become world facts |

### Fit on a developer machine

[Fit](docs/SPECIALIZATION.md) accepts one to five embedding models. With a compatible quantizer it can compare Q8_0 and Q4_K_M candidates from floating-point GGUF sources, leaving the originals intact. Bring an existing quantized encoder or use `vector-request` and `fit-vectors` with a host encoder. Generators use a separate provider contract.

1. **Split the task.** Ferry answers cover fare, schedule and lodging. Guide decisions cover destinations and stopping. Keep training, calibration and unseen evaluation examples disjoint. New instances can reuse known verbs. Adding a new class changes the task.
2. **Freeze the base model.** Normalize embeddings and train three small heads per task for direct routing, acceptance and target selection. The reference fit uses class-balanced cross-entropy, AdamW and 80 full-batch updates. It exports per-row scaled int8 weights.
3. **Price the mistakes.** An incorrect active outcome costs five times a miss during calibration. Pick variants and thresholds on validation data. Test again on unseen wording, since multiple encoders can repeat the same mistake.
4. **Respect a frame budget.** The [frame policy](godot/addons/gamecue_ai/frame_policy.gd) supports fast, auto, parallel and review modes. Expired or invalidated results fall back. The second pass cannot introduce a new destination.

Inspect the example recipe and reproduce the published decision audit before replacing the inputs with your game data.

```sh
python tools/gamecue_fit/fit.py inspect --spec examples/fit/ferry.json
python benchmarks/field_audit.py --check
```

## Downloads

**0.6.1** · [Browser playground](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip) · [Godot store-format ZIP](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-Store-0.6.1.zip) · [Press kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Press-0.6.1.zip) · [Installation](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/godot/addons/gamecue_ai/README.md)

**Windows builds with models remain on 0.6.0** with [their own checksums](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/SHA256SUMS.txt). The new habits and umbrella scenes ship in the browser playground and updated Godot demo.

Start with **[Windows Full](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Full-0.6.0.zip)**. Extract the entire directory and run `GameCueAI.exe`. Keep the DLLs and licenses alongside the executable. To edit the scene, open the Fitted Kit's `project.godot` with Godot 4.8. Sizes below are compressed decimal MB.

| Windows x64 | MB | What runs |
| --- | ---: | --- |
| [Full](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Full-0.6.0.zip) | 100.2 | Playable game with Chinese and English BGE encoders, fitted ferry classifiers and retrieval |
| [Review](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Review-0.6.0.zip) | 551.3 | Playable game with Chinese BGE Q8 and Qwen2.5-0.5B-Instruct Q4_K_M. Try “Pass whichever is easiest to reach”. This build omits the fitted pair |
| [Fitted Kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Fitted-Kit-0.6.0.zip) | 62.6 | Editable project, native adapter and the Full model profile |

### Try three scenes

![Mei waits at the camp boundary for the player's decision](docs/camp-en.png)

- **[Rain House](docs/COMPANIONS.md)** — try the breakfast interruption, switch layouts and lock the red case before confirmation. Use **Carry logs** to see the 450 ms preparation and the stop before the camp boundary. An arrow key takes over. Escape cancels. Enable **Tap Mei for hints** and click her within three seconds after a blocked action. F6 saves and F9 restores the room and witnessed events.
- **[North Bay Ferry](docs/SPECIALIZATION.md)** — switch from Talk to Guide to Bag. Ask the fare, decline a trip to the pier and search for a ticket. Close an inn before committing to a route. The game can reject the request without choosing a different location.
- **[Rain Market](docs/CROWD.md)** — choose **Rain House ▾ → Crowd in the rain**. Ring a bell with a click, start rain with Space, interrupt a pedestrian with right-click, switch scheduling with Tab and return with Home.

| Developer downloads | Contents |
| --- | --- |
| [Godot addon](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-0.6.1.zip) · [Demo](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-demo-0.6.1.zip) | No weights. Includes authored dialogue and the project-side examples |
| [Unity package](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/com.lsm.gameai-0.6.1.tgz) | Managed SDK and Harbor sample |
| [CLI and SDK](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-tools-0.6.1.zip) · [Source](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-source-0.6.1.zip) | Desktop tools, local bridge and source snapshot |
| [Fit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Fit-0.6.1.zip) | Recipes, training utilities, replay checks and Agent Skill |
| [Evidence archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-benchmarks-0.6.1.zip) | Open `index.html` offline. Includes raw records, charts, errors and verification scripts |

[Verify SHA-256](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/SHA256SUMS.txt) · [Release checks](docs/VERIFICATION.md) · [Previous releases](https://github.com/ehu66666y/gamecue-ai/releases)

## Your first Godot scene

Copy [the addon](godot/addons/gamecue_ai/) into `res://addons/gamecue_ai/`. Enable **GameCue AI** in Project Settings → Plugins. Check that the project has one `GameCueAI` autoload. Copy [ferry.en.json](godot/data/ferry.en.json) to `res://data/`. The addon ZIP keeps example JSON under `gamecue_examples/`. Attach this script to a Label and press F6.

```gdscript
extends Label

var policy := preload("res://addons/gamecue_ai/frame_policy.gd").new()

func _ready() -> void:
    if GameCueAI.load_pack("res://data/ferry.en.json") != OK:
        text = "Check the ferry pack path"
        return
    var cue: Dictionary = GameCueAI.get_cue("ferry.ask")
    if cue.is_empty():
        text = "Missing ferry.ask"
        return
    cue.language = "en"
    cue.input = "How much is the fare?"
    text = cue.fallback
    if GameCueAI.bundle_status.state == "warming":
        await GameCueAI.bundle_ready
    if not is_inside_tree():
        return
    var reply: Dictionary
    if GameCueAI.has_specialists():
        reply = await policy.suggest(GameCueAI, cue)
    else:
        reply = await GameCueAI.run_cue(cue)
    if is_inside_tree() and not reply.is_empty():
        text = reply.text

func _exit_tree() -> void:
    policy.clear()
```

The fallback appears immediately. A fitted answer can replace it when the model is ready. Keep the addon, native runtime and `gamecue/` data from the same kit. Export with `*.json,*.gguf` included. [Complete walkthrough](docs/GODOT-QUICKSTART.md) · [Bundling](docs/BUNDLING.md) · [Godot API](godot/addons/gamecue_ai/README.md)

### Deployment tiers

| Capability | Ship with the game | Failure behavior |
| --- | --- | --- |
| `offline` | Authored packs, no weights | Display the fallback immediately |
| `intent` | Local encoder and approved lines | Use the authored fallback when uncertain |
| `generate` | Compatible decoder and optional encoder | Try matching before falling back to a scripted line |

All three run offline. The default `auto` uses installed capabilities. A call can reduce its tier ceiling. Keep plot-critical lines tied to game IDs. **Image and video generation are disabled by default.** The [media channel](docs/CONTROL-MEDIA.md) accepts an explicitly configured adapter and falls back to an existing asset. The downloadable games contain no image or video model.

Unity and C# share the [managed SDK](packages/com.lsm.gameai/README.md), including `IGameModel`, `ITextEmbedder` and `IBundleRuntime`. The Windows Godot extension is engine-specific. Other engines can use the [JSON contract](docs/openapi.json) and optional [loopback bridge](src/LSM.GameAI.Bridge/). Retain stable IDs across locales and translate facts, candidate labels, responses and fallback lines.

## Benchmarks

### 0.6 · How often does the next sentence work?

![110 unseen follow-ups, first run per configuration. New session 79 of 110 in all three tiers](docs/figures/field-en.svg)

| Review configuration, first exposure | Earlier 0.6 adapter | New session |
| --- | ---: | ---: |
| Exact matches | 42/110 (38.2%) | 79/110 (71.8%) |
| 95% Wilson reference interval | 29.6–47.5% | 62.8–79.4% |
| Median | 0.107 ms | 0.163 ms |
| P95 / P99 | 13.484 / 15.953 ms | 0.421 / 0.451 ms |
| Wrong concrete proposals | 0 | 1 |
| Moved without confirmation | 0 | 0 |

**40 corrections, three regressions and 28 shared failures.** The session matched 56/78 Chinese and 23/32 English inputs. Only 29 of 48 requested previews were correct. The remaining 19 requests got no concrete preview. All 34 asides retained the pending selection, with 29 correct replies.

Case 67 was a recollection of using a stove as a child. Mei incorrectly offered to light it and dropped the umbrella selection. No fire was lit. Only five of eight cancellation requests were recognized. Four other requests were cancelled in error. Keep an independent stop control and require confirmation before spending an item or advancing the story.

**How we tested.** A separate AI agent wrote 112 synthetic turns without access to the source or earlier fixtures. Two exact normalized matches were excluded. The [protocol](benchmarks/field.lock.json) and implementation were committed before the run. Godot received the input and layout without labels. Two adapters × three tiers × three passes produced 1,980 rows. Only the first pass counts toward accuracy. No label changed on repeats. The interval illustrates sampling uncertainty in a single setting. No external player study was conducted.

**How we timed it.** Submission to a stable host decision, including misses and callback waits. Startup took about 1.43 seconds on the first Review run, plus 167 ms of idle prefill. Both are excluded. All three new configurations matched the same 79 items. **None of these turns called the decoder.** The shorter tail reflects changes to session handling. The median rose.

[Complete method](docs/SESSION.md) · [Original 112 cases](benchmarks/results/2026-12-13-field/original.json) · [Paired CSV](benchmarks/results/2026-12-13-field/trials.csv) · [Independent verifier](benchmarks/field_audit.py)

### 0.6 · What happens when Qwen actually runs?

![Binary classification with and without prefix reuse](docs/figures/cache-en.svg)

The local reader compares two interpretations of an indirect reference. Over 20 prompts in four blocks, off/on/on/off, each setting has 40 calls. The median fell from **170.22 to 24.95 ms** with KV prefix reuse. Initial fill still cost 170.92 ms. Timing includes tokenization and Godot interop. Caching avoids repeated work. It cannot fix a wrong interpretation.

![One, two and four logical processors with and without prefill](docs/figures/budget-en.svg)

A separate 32-turn set matched 29 on first exposure and 32 after revisions. On those **same revised cases**, one and two logical processors each matched 30 without prefill and 32 with prefill. The two warm reader callbacks took 96.1 and 89.4 ms on one logical processor, 26.9 and 26.2 ms on four. Two calls cannot establish tail latency. The Windows CPU limits do not reproduce mobile thermals. [Raw runs and failures](benchmarks/TURNS.md)

### 0.6 · Can a hundred characters react without a hundred model calls?

![Rain Market running in Godot with one hundred pedestrians and four awnings](benchmarks/results/2026-12-13-crowd/crowd.png)

One shared rain event, filtered individually for each character, needs no text model. Of 100 pedestrians, 12 used umbrellas and 88 reached shelter. Exactly one character claimed the spare umbrella. The headless first-update P95 was 0.175 ms for shared input and 0.306 ms for separate events. A distinct 240-frame graphical run at 1000 × 600 and a 60 FPS cap recorded **16.725 ms P95 frame interval**, 0.071 ms update and 3.603 ms draw submission. These different measurements are not additive. [Protocol](docs/CROWD.md) · [Frame timings](benchmarks/results/2026-12-13-crowd/frames.json)

### 0.5 · Did known examples generalize?

![Initial set, revised replay and new utterances](docs/figures/room-en.svg)

A fresh set matched 28/32 with two misses and two unsolicited previews. Local retrieval did not improve the score. In 24 separate physics cases, 12 succeeded, eight were blocked and four failed en route. [Errors](benchmarks/CABIN.md) · [21-step trace](examples/cabin/replay.json)

### 0.4 · When does an extra model help?

![Four frozen base encoders at two time budgets](docs/figures/transfer-en.svg)

Qwen3-Embedding-0.6B completed no Fast inference within 16 ms in this comparison. All 40 correct outcomes came from fallback. At 250 ms it matched 93/104. In a separate test the fast guide matched 67/72 requests. Requiring agreement missed 22. Review recovered 16. Reviewing answers fixed five votes and broke two. [Protocol](benchmarks/SPECIALISTS.md) · [Resource limits and CUDA training](benchmarks/RESOURCES.md)

### 0.3 · Startup and response time

![Historical first load and ferry fare response medians](docs/figures/latency-en.svg)

Twelve first starts and 24 Chinese fare questions per tier. These historical results used the 0.3 Windows builds. [Timings, hardware and wrong movements](benchmarks/)

### Reproduce the results

Use Python 3.11+ in the checkout. The following commands reprocess archived observations without starting a model.

```sh
python benchmarks/field.py --check
python benchmarks/field_audit.py --check
python benchmarks/field_chart.py --check
python benchmarks/runtime_figures.py --check
python benchmarks/turns.py --check
python benchmarks/crowd.py --check
python benchmarks/overview.py --check
python benchmarks/compare.py --check
python benchmarks/resource_report.py --check
```

For a new crowd run, set `$engine` to the Godot 4.8 executable and choose an unused output folder.

```powershell
python benchmarks/crowd.py --engine $engine --test
python benchmarks/crowd.py --engine $engine --out .artifacts/my-crowd-run
python benchmarks/crowd.py --check .artifacts/my-crowd-run
```

The reference machine runs Windows 11 x64 with a Ryzen 9 9950X3D2 and RTX 5090. Player inference uses CPU. Unity managed code was compiled and tested under Mono. Unity Editor play mode, phones and consoles remain unverified. See [verification](docs/VERIFICATION.md) and the [feature audit](docs/FEATURE-AUDIT.md).

## Guides and feedback

- [API](docs/API.md) · [Integration](docs/INTEGRATION.md) · [CLI](TOOLS.md) · [Python](examples/python/game_ai.py) · [3D navigation](docs/NAVIGATION.md)
- [Model selection](docs/MODELS.md) · [72 on-device ideas](docs/ON-DEVICE.md) · [Related projects](docs/ALTERNATIVES.md) · [Research](docs/RESEARCH.md) · [Roadmap](docs/INTERACTION-ROADMAP.md)
- [Report a bug](https://github.com/ehu66666y/gamecue-ai/issues/new?template=01-bug.yml) · [Integration help](https://github.com/ehu66666y/gamecue-ai/issues/new?template=02-integration.yml) · [Request a feature](https://github.com/ehu66666y/gamecue-ai/issues/new?template=03-feature.yml)
- [Support](SUPPORT.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Report a security issue privately](SECURITY.md)

Include your engine version, reproduction steps and the expected game state. Remove credentials, private paths and player transcripts from public reports.

## Credits and license

Created by **[LSM](https://github.com/ehu66666y)**. AI assisted with the test workflow, regression cases, promotional illustrations, scene drawing code and parts of the implementation, dialogue and documentation. The Godot Store screenshots show the running example. [See how AI was used and inspect the replay script](AUTHORS.md#how-ai-helped-during-development).

Thanks to the Godot, llama.cpp, PyTorch, BGE and Qwen communities. GameCue AI's original code, documentation and examples use [Apache-2.0](LICENSE). Retain applicable [notices](NOTICE) and review the [distribution checklist](docs/LICENSE-GUIDE.md). Models, runtimes and engine components keep their respective licenses.
