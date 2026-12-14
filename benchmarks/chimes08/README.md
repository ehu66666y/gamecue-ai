# Star Chimes · Two listeners, one score

[简体中文](README.zh-CN.md) · [Recorded decisions](../results/2026-12-14-chimes08/README.md)

**A scripted teaching example and development regression for Godot 4.8.** Two listeners can annotate a chime on an imaginary score. A moving screen cuts off only one sight line. The player can stop, change their mind or confirm a new suggestion. Only the host's final check can add a note to the in-memory journal.

The initial language run exposed a wrong preview. The gold chime was behind the screen or no longer permitted. Both objects shared the name “chime”. Asking for the gold chime could suggest the violet one still in view. We used these cases while changing the SDK. This is a repeatable regression check on familiar prompts. It cannot estimate accuracy on new people, scenes or devices.

## Verify the records without an engine

Use Python 3.11 or newer from the source root. Verification uses the standard library, runs no game and makes no network requests.

```sh
python -I -B benchmarks/chimes08/run.py --check
python -I -B benchmarks/chimes08/run.py --check --require-no-regressions
```

The first command checks the original hashes, current evidence, all 1,270 interaction checks and the independently recomputed speech scores. It prints each unmet quality goal even when the records agree. The second also returns a nonzero exit code for any wrong preview or any previously correct decision lost. An unchanged total can hide new misses. Read the affected IDs in the [summary](../results/2026-12-14-chimes08/replay/summary.json).

## Capture the current addon

Supply an already verified official Godot 4.8 stable executable from build `6b1d9928d`. On Windows use the console executable. Choose a new destination. The script refuses to overwrite a previous capture.

```powershell
python -I -B benchmarks/chimes08/run.py --capture .artifacts/chimes-local --godot "$engine"
python -I -B benchmarks/chimes08/run.py --check .artifacts/chimes-local
python -I -B benchmarks/chimes08/run.py --check .artifacts/chimes-local --require-no-regressions
```

The runner stages an empty project, the six fixed host files and the checkout's Godot addon scripts in a temporary directory. It redirects home, cache and log paths there. A build check runs before any project script. The recorded manifest contains hashes of the selected executable, runner, hosts and staged addon scripts. A new capture can use a changed addon. Verifying a historical result needs no copy of that historical runtime. Hashes identify the recorded bytes and do not authenticate an executable.

No account, reviewer service, native extension, real microphone or hardware connection is used. The coordinator's three-number vectors are hand-authored. Its asynchronous callback is a one-frame fixture that can propose the gold chime. Neither tests a trained model.

## What the checks cover

| Host script | Checks | Conditions |
| --- | ---: | --- |
| [main.gd](host/main.gd) | 50 | Separate views and input streams, shared ledger, two local votes, delayed advice, explicit confirmation, stop, reselect and 1–128 objects |
| [optics.gd](host/optics.gd) | 18 | Godot 2D ray occlusion, anonymous sound, turning away, memory expiry, withdrawal and a new instance under the old ID |
| [boundaries.gd](host/boundaries.gd) | 50 | Events during review, conflicting claims, old receipts after loading, invalid sight samples and 2–128 namesakes |
| [stress.gd](host/stress.gd) | 1,152 | Ordinary and catalogued observations, changing input order, two languages and six room sizes |
| [speech.gd](host/speech.gd) | 240 decisions scored separately | Missing objects, unknown modifiers, alternatives, negation, corrections, questions and withdrawal |

Two seats share a world and separate permissions. The direct stream receives only the valid frame's actor, revision and items. The coordinator receives the original frame. The host stores `gold` as a tag and publishes English and Chinese aliases as one feature group. It never reintroduces a hidden object to interpret a phrase. Over eight eligible namesakes, the host keeps the clarification and sends no truncated review.

### Speech scoring

The 20 authored intents repeat across English and Simplified Chinese, two command paths and three views. Only listener io handles this diagnostic. With both objects visible, both are eligible. With a screen, only the violet one is sensed. With permission withdrawn, both are physically visible and only the violet one is eligible. The direct path enables strict reference. The coordinator uses local advice with the simulated reviewer disabled.

[Inputs](fixtures/inputs.jsonl), [expected targets](fixtures/expected.jsonl) and the [host vocabulary](fixtures/vocabulary.json) are frozen. The original host contains its own prewritten checks. Python independently derives the suggested target from each returned turn and compares it with the fixed table. An empty expectation requires no confirmable target. A missing required preview is a miss. A wrong or unwanted target is a wrong preview. The host flags wrong proposals and writes, while the scorer also counts misses. These 240 requests never press Confirm. The zero writes in this part say nothing about an accepted wrong suggestion.

### Paired stress trials

There are 48 windows per language, room size and cache policy. Each request is confirmed. Stable windows must write exactly once. Stop, occlusion, permission withdrawal, replacement, expiry and manual takeover each require zero writes. Each window retries the old receipt. The scorer reconstructs the target, listener, generation, expected delta and accumulated journal length. Each cached trial must match its uncached counterpart, excluding wall time.

Timing starts with view construction and ends when the first local Ask returns. The first eight windows per group warm up the run. P50 and P95 use nearest ranks among the other 40. Registration, subsequent confirmation, settlement and rendering are outside the interval. This is a single headless workload with scripted inputs. A game needs its own tests of frame time, user language, confirmation behavior and adverse changes.
