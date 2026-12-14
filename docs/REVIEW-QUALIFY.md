# Should the host ask a second model?

[简体中文](REVIEW-QUALIFY.zh-CN.md) · [Broker](REVIEW.md) · [Integration Skill](../skills/gamecue-review/SKILL.md) · [Host outcomes](WORLDCHECK.md)

A fast second opinion can make a good first decision worse. Start with review disabled. Check the candidate on the same public choices the actor can observe. Keep advice out of gameplay during qualification. The offline test measures the **reviewer's answer**, not the improvement over the game. To measure that difference, also log what the local path would have done and replay the final decisions and effects in WorldCheck.

## Recount the published evaluation first

Use Python 3.11+ in a checkout or at the root of the [Edge Study ZIP](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Edge-Study-0.8.0.zip). Both programs are in the developer tools, Fit and benchmark kits too. The 64 sample prompts and answers are separate from those kits and the players.

```sh
python -I -B -S tools/gamecue_review/record.py benchmarks/providers08/prompts.jsonl --arm first --rotate
python -I -B -S tools/gamecue_review/qualify.py benchmarks/providers08/prompts.jsonl benchmarks/providers08/answers.jsonl benchmarks/results/2026-12-14-providers08/observations.jsonl --arm cached --baseline direct
```

The first command validates 64 inputs and makes **zero calls**. The second prints a JSON report and returns **1** as expected. Cached HTTP matched 12/64 and returned 45 wrong previews. Direct GGUF matched 33/64 with seven wrong previews. Both ran the same small weights in different configurations. The saved recordings predate per-row prompt hashes. Recount the pinned inputs with `python -I -B -S benchmarks/providers08/check.py --check`. Do not use the order study's raw rotated records here. Its checker reverses the temporary slot assignment first.

## Make a panel for an unfamiliar scene

Keep these two UTF-8 JSONL files private. These two lines teach the format and are far too few to pass. Use a new positive integer ID per turn. Keep names free of personal information.

**prompts.local.jsonl**

```jsonl
{"id":1,"world":"weaving","lang":"en","text":"Check the brass shuttle, sorry, the oak one.","choices":[{"id":"c1","label":"Inspect the brass shuttle","kind":"inspect","rank":1},{"id":"c2","label":"Inspect the oak shuttle","kind":"inspect","rank":2}]}
{"id":2,"world":"weaving","lang":"zh","text":"梭子先别动了。","choices":[{"id":"c1","label":"查看铜梭","kind":"inspect","rank":1},{"id":"c2","label":"查看木梭","kind":"inspect","rank":2}]}
```

**answers.local.jsonl**

```jsonl
{"id":1,"family":"repair","choice":"c2"}
{"id":2,"family":"withdraw","choice":"abstain"}
```

Use 1–8 public options, or 2–8 for rotation. Assign consecutive IDs and unique ranks starting at one. The rank stays with the object. Kinds are `bring`, `visit`, `light`, `dialogue`, `inspect`, `follow`, `gesture` and `custom`. Use the same choices that the actual host could legitimately offer at that instant. Exclude hidden objects and persistent world IDs.

| Reference family | Required choice | Why include it |
|---|---|---|
| `literal`, `paraphrase`, `repair` | One offered ID | Check synonyms and a correction that changes the target. |
| `ambiguous` | `clarify` | Identical labels must not let rank silently decide the answer. |
| `withdraw`, `reported`, `aside` | `abstain` | Test reversal, a quotation and unrelated conversation separately. |

Freeze new scenes and expected answers before collecting results. Keep related paraphrases in the same split. Include crowded, hidden and missing-target cases. Have a second person label ambiguous examples independently. Save the exact model hash or deployment identifier, quantization, runtime, prompt version, broker policy, hardware and time budget separately. Never send the answer key, a save or a credential with a prompt.

## Optional live exercise on the two public examples

Only after inspecting [your own trusted broker](LOCAL-REVIEW.md), provide its temporary `GAMECUE_REVIEW_TOKEN` to the recorder process through the environment. Do not pass a provider key. Verify the process and port **before** authorizing calls. `--expect` checks the response after dispatch. It cannot prevent a misconfigured broker from forwarding requests. No URL is accepted. The recorder connects to 127.0.0.1.

These commands spend **four** attempts on a running local GGUF broker. Use new output paths. For a larger panel supply the exact count per run and plan for both the rate limit and process budget (60 attempts by default). For LAN or hosted testing, obtain explicit permission for the endpoint, inputs and cost first, then use the matching source `lan` or `remote`. The source is not a provider-selection switch.

```sh
python -I -B -S tools/gamecue_review/record.py prompts.local.jsonl --arm first --expect gguf --port 19772 --per-minute 6 --deadline-ms 4000 --allow-calls 2 --out first.local.jsonl
python -I -B -S tools/gamecue_review/record.py prompts.local.jsonl --arm rotated --rotate --expect gguf --port 19772 --per-minute 6 --deadline-ms 4000 --allow-calls 2 --out rotated.local.jsonl
python -I -B -S tools/gamecue_review/qualify.py prompts.local.jsonl answers.local.jsonl rotated.local.jsonl --arm rotated --comparison first.local.jsonl --baseline first
```

The second pass moves the first option to the end and restores original IDs on output. The comparison joins by ID and checks prompt digests on new records. Keep the first response, including a timeout. No retries. A partial file cannot qualify. Inspect `paired.harmful`, `paired.newWrongPreview` and `paired.helpful` together. Agreement between two weak answers carries no execution authority.

## Decide before connecting the reviewer

- **0** means `shadow_only`. Observe privately without changing the game's result. **1** means `rejected`. **2** means bad input, inconsistent observations or an invalid invocation.
- Defaults require 64 turns, 32 requested actions, four examples of each family, ≥95% exact usable answers, ≥95% correct targets among requested actions, zero wrong previews, zero missed withdrawals and all-turn client P95 ≤4,000 ms. This is an optional asynchronous budget, far longer than one frame. Set a stricter `--max-p95-ms` when necessary.
- Local fallback never earns primary credit. It can still prevent a wrong preview. Compare `includingFallback`, `received`, `timeouts`, `mistarget`, `unrequested` and `miss` by language, world and family. `wilson95` describes uncertainty under independent sampling. Correlated synthetic examples limit that interpretation. Unknown provider token counts remain null.
- The thresholds screen aggregate point estimates. Inspect smaller groups, tail latency, cold start, frame stalls, cancellations during inference, lost observations and stale writes under real host load. A passing score cannot authorize a physical action, automatic movement or a cloud call.
