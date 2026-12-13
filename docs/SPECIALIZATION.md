# Fit a scene to local models / 在本机训练场景专用分类器

**GameCue AI 0.4 development preview · LSM** · [First Godot scene](GODOT-QUICKSTART.md) · [Measurements](../benchmarks/SPECIALISTS.md) · [Agent Skill](../skills/gamecue-integrate/SKILL.md)

Keep the base model frozen. Train a small classifier to recognize the choices your game already supports. The reference integration uses a different set of heads for directions and ferry questions. A second pass can check **whether** a request should be accepted and **which** target the player meant. It produces short IDs. An answer uses game-authored text. An action needs a separate engine decision.

保留底模，训练针对当前关卡的轻量分类器。带路和问答的参数分开。第一轮选择候选 ID，第二轮可以分别判断“现在该不该响应”和“目标是哪一个”。回答从游戏台词表选取，行动由游戏确认。这个流程没有更新底模参数，也没有训练自由对话大模型。

## Choose the interface / 选择接入方式

| Local provider | Developer workflow | Runtime |
| --- | --- | --- |
| llama.cpp-compatible **embedding** GGUF | `fit` can compare Q8 and Q4 builds and train three int8 heads per task | Godot 4.8, reference adapter for Windows x64 |
| A host encoder, e.g. a platform ML runtime | `vector-request` → your encoder → `fit-vectors` | Godot `configure_specialists` with a worker-safe callback |
| An asynchronous text generator | Wrap each provider as `IGameModel`. Return a single ID from a known list. | Unity / C# `ControlPanel` or existing GameAIClient |

Models that cannot produce embeddings need a provider for their actual task. Decoder-only embedding models can use last-token pooling. Generic chat models do not automatically become suitable encoders. The native adapter reads GGUF pooling metadata first. Without it, encoder models use mean pooling and causal models use the last token. Output width must be 1–2,048. The adapter's context limit for embeddings is 512 tokens. Use trusted binaries and weights. A hash identifies a file but cannot establish its safety.

流程按能力接入。支持向量输出就能使用分类器，文字生成模型可接 C# 的异步 ID 选择。GGUF 优先按元数据池化。没有声明时，双向编码器取平均，因果模型取最后一个令牌。向量宽度 1–2,048，原生向量上下文 512 个令牌。专用前缀、分词和其他推理格式可放进外部适配器。当前没有通用的 ONNX、LiteRT 或任意模型自动转换器。

## Prepare a recipe / 准备任务

Copy [the scene recipe](../examples/fit/ferry.json). File references are relative to the recipe. The environment names a deployment. One recipe can cover up to 32 independent tasks, each with one or more languages.

- **Control** uses the engine's control JSON. The fallback must be idle or stop. The profile binds the actor, options and halt phrases. Add optional language-specific `block` substrings for the scene. The reference guards were written for ferry directions. Inspect them for false matches.
- **Answer** uses a dialogue cue with 2–8 authored routes. Keep the fallback label out of the route list. The label `unknown` in the example selects the fallback line. Write a neutral line if irrelevant questions should never reveal scene details.
- **Splits** are JSON arrays of `id`, `language`, `input` and `expected`. Include every label for every language in training and validation. Avoid spelling variants and paraphrases across splits. The validator detects duplicate IDs and normalized text within each task. It cannot detect all paraphrases. Substitute a new blind set for future development after examining test results.

每个任务配置训练、验证、测试三份独立数据。训练和验证需覆盖各语言下的每个标签，测试集应包含容易误触发的提问、转述、条件句、否定句和混合目标。游戏侧要把关卡允许的动作、回答和回退项定义清楚。模型不会自动发现游戏里的可用目标。切换关卡或修改动作表后重新绑定对应配置。

## Build on a developer machine / 开发机一条命令特化

Use Python 3.11+ with PyTorch in the development environment. The reference build used PyTorch 2.14.1 with CUDA 13 on an RTX 5090. `--device cpu` also works. A GPU affects training. The supplied Godot extension runs on the CPU. No Python package is required on the player's computer.

Use a matching Godot 4.8 console executable, the current native adapter, and optionally the official `llama-quantize` from the same llama.cpp build. [Native build prerequisites](BUNDLING.md) apply to a source checkout. Set the environment variables below to your own trusted local files. Keep the quantizer with its dependencies. The fitting CLI never downloads a model or invokes arbitrary hooks from a recipe.

```powershell
$engine = $env:GODOT_CONSOLE
$quantizer = $env:LLAMA_QUANTIZE
python scripts/build_native.py --engine $engine
python tools/gamecue_fit/fit.py inspect --spec examples/fit/ferry.json
python tools/gamecue_fit/fit.py fit --spec examples/fit/ferry.json --engine $engine --quantizer $quantizer --model $env:ENCODER_A --model $env:ENCODER_B --device auto --threads 2 --budget-ms 16 --split validation --repeat 3 --out .artifacts/fit-run
```

Supply one to five `--model` paths. Pass `--runtime` to use an already built adapter. With `--quantizer`, float GGUF files yield Q8_0 and Q4_K_M candidates. The source is read-only. Existing quantized tensors skip conversion. Without a quantizer, the provided file is used as-is. The tool refuses duplicate weight hashes, although two differently quantized files from the same base can still be correlated. Prefer independent sources. Keep each run in a new directory.

准备好 Godot、原生扩展和开发环境后，最后一条命令会完成整个流程。只用一个模型就删去第二个 `--model`。已有原生扩展可用 `--runtime` 指定目录。提供量化器时比较两种精度，已经量化的文件直接保留。使用全新输出目录。训练可选 CPU 或 CUDA，玩家端只需已打包的模型和推理运行库。

1. **Fit.** Only train and validation inputs reach the encoder during fitting. Normalize vectors and train a direct route head, a binary accept/reject head and a target-only head per task. The heads use class-balanced cross-entropy, AdamW and 80 full-batch updates. Weight rows are quantized to int8 with per-row scales. Bias is retained in floating point. See [training code](../tools/gamecue_fit/train.py).
2. **Select.** Tune margins on validation using the exported heads. A miss costs one, a wrong active outcome costs five. For selecting an encoder variant the loss per task and language is capped at 0.5, then summed. Ties favor smaller files, followed by lower measured inference time. Auto can enable confirmation or recovery if validation improves without extra false active outcomes. This can still harm new cases.
3. **Replay.** The emitted kit runs in a clean headless Godot project. The test labels stay in the evaluator. `--split validation` is appropriate during iteration. Reserve `--split test` for the frozen evaluation. An exit code of zero means the experiment completed. Decide whether the measured errors satisfy your own release criteria before shipping.
4. **Use.** `kit/addons/gamecue_ai` and `kit/gamecue` go into the game project. `training.json` records losses, weight hashes, device and routing. `evaluation.json` and `decisions.csv` contain timing and error breakdowns. Inspect and distribute applicable notices separately. Do not distribute the training environment or private player data.

实际训练只更新三个小分类器。验证阶段将漏答计 1，错误响应计 5，再选择精度、置信度阈值和复核策略。引擎复测会输出错误率、误触发、错目标、漏报、复核纠错与改错次数、P95、超时和预测性跳过。运行成功只说明流程执行完毕，发版标准由游戏自己设定。

## Frame deadlines / 帧预算

The ferry demo uses three paths. A button can address a line directly. For a free-form request, let Godot select a short ID. For a costly or irreversible action, use a preview and wait for a fresh input from the player. The demo has no listener that turns a typed request into movement.

渡口示例里，预设问句直接取台词。自由输入由本地模型在已知选项里判断。带路建议必须由玩家另按一次目标按钮，旧语义接口也用 `preview_control`，不会向 `control_ready` 的订阅方发布行动。

```gdscript
var policy := preload("res://addons/gamecue_ai/frame_policy.gd").new()

func suggest_destination(request: Dictionary) -> Dictionary:
    var reply := await policy.suggest(GameCueAI, request, "fast")
    if reply.is_empty() or not reply.get("requiresConfirmation", false):
        return {}
    return reply
```

| Mode | Behavior |
| --- | --- |
| `fast` | One validation-selected encoder for the task and language. Recommended for active gameplay. |
| `auto` | Run the primary model first. On a low-margin result, invoke the eligible secondary checks only when enabled by validation and within budget. |
| `parallel` | Send one request to all configured encoders concurrently. Require a strict majority of the original panel. Ties fall back. |
| `review` | Run the full panel and recheck acceptance and target using two different heads per embedding. If the lead makes the same active choice twice and at least half the checks agree, that choice wins even over a first-round majority. Otherwise accept the checks’ majority only if it appeared in round one. |

For control in `auto`, a lone encoder that initially chose the fallback cannot reverse that decision with a second head on the same vector. The reply stays at `lowConfidence` with `review.recoveryBlocked`. Run the [recorded replay](../benchmarks/SPECIALISTS.md#runtime-follow-up--运行时复测) to see the failure that prompted this rule. The native CPU backend checks a monotonic deadline during inference. A host can still be descheduled or deliver a late callback. Discard expired results at the point of use.

自动模式下，如果只有一个编码器投了停步票，同一向量上的另一个分类器不能再把它改成移动。原生 CPU 推理会检查剩余时间，系统暂停调度或帧卡顿仍可让回调迟到。

### Check the chosen target / 先听懂，再看能否到达

```gdscript
const Access := preload("res://addons/gamecue_ai/control_access.gd")
var inn_closed := true

func available(_choice: String, target: String) -> Variant:
    if target == "inn_gate":
        return "inn.locked" if inn_closed else ""
    return "" if target == "dock_end" else null

func preview(current_request: Dictionary, reply: Dictionary) -> Dictionary:
    return Access.assess(current_request, reply, available)
```

Use the current actor and revision. Empty means invalid or stale. `none` means no proposal. `blocked` retains the winner and reason. `preview` is display-only. Recheck live permissions and the route when the user confirms. Keep destination IDs stable and resolve prices or availability from game state. Removing the best match before classification can send a player to the wrong place.

运行 `GameCueAI.exe -- --inn-closed` 可复现。回调返回空字符串代表可达，原因 ID 代表受阻，未知目标按不可用处理。关门不改变玩家原意，也不会让第二名递补。参见[渡口示例](../godot/demo/ferry.gd)和[角色动作](MOTION.md)。

### Authored answers and reuse / 预写回答与重复请求

For exact, game-authored questions use the full cue including its explicit language. Only `fast` and `auto` use this shortcut. Every field other than the input must match the original template. A phrase edit, a new context or a different catalog bypasses it. A failed registration returns false. The sample uses this for the buttons and matching typed questions. The measured model accuracy runs never use it.

```gdscript
func ask_fare() -> Dictionary:
    var cue := GameCueAI.get_cue("ferry.ask") # Load the English pack first.
    if not policy.bind_answers(cue, {"How much is the fare?": "fare"}):
        return {}
    cue.input = "How much is the fare?"
    return await policy.suggest(GameCueAI, cue)
```

For the raw API use `await GameCueAI.specialize(request, "review", 34)`. It returns `review.votes`, `review.checks` and worker timing where available. The system compares IDs. Calling the same deterministic generator repeatedly is not independent evidence. C# offers an actual second generation round using a changed validation instruction and reversed candidate order. It runs only if the remaining budget is sufficient.

The scene policy defaults to two estimated frames, clamped to 12–67 ms. Pass an explicit positive budget to override it. A short budget may return `budget` immediately. The engine discards expired predictions. The callback itself can arrive later than the budget. A hit reuses only an ID, reprojected onto the current request. Up to 32 successful entries are kept for two seconds, keyed by client, provider revision, mode and the exact request except its actor revision. Concurrent identical requests with the same budget share one pending inference. Clearing the policy also invalidates pending results. Include changing world facts in `context` and call `policy.clear()` and `GameCueAI.cancel_current()` on scene changes, manual override or provider changes. Check the actor revision and permissions again at confirmation. Keep steering, collision and animation in the engine.

建议从 `fast` 开始。若采用 `review`，首位模型的两次选择相同且至少一半复核票支持它，首位模型即可推翻第一轮多数票。复核可能引入错误。普通场景用每个场景单独的策略对象，默认预留约两帧。手动预算不足时可以提前放弃。重复命中只复用 ID，重新映射本次请求，不重放动作。同预算、同内容的并发请求合并成一次推理。缓存最多 32 条、保留两秒。更换模型、切换档位或修改场景内容会使旧建议失效。预设问答可用 `bind_answers` 直接绑定，要求原句和台词表完全匹配，只对问答生效。角色版本只用于当前回复，世界状态变化应写入上下文或主动清缓存。动作确认前必须再次检查实时目标和可达性。不要把物理更新放进模型循环。

## Other runtimes / 新模型与其他运行时

```powershell
python tools/gamecue_fit/fit.py vector-request --spec examples/fit/ferry.json --out .artifacts/input-batch.json
python tools/gamecue_fit/fit.py fit-vectors --spec examples/fit/ferry.json --vectors .artifacts/encoder-result.json --out .artifacts/profile.json
```

A host encoder consumes the ordered `inputs` and returns a JSON object with `schema` equal to 1, the original `batchSha256`, lowercase `modelSha256`, measured integer `p95Us` and a `vectors` array in the original order. Repeat `--vectors` for more independent encoders. The request contains game text, so keep it local. The host owns model-specific preprocessing, quantization and benchmarking. The batch hash guards against a mix-up and cannot prove the encoder produced the right rows.

Register `GameCueAI.configure_specialists(profile, model_hashes, encode)` with the parsed JSON, ordered verified file hashes and a thread-safe Callable. It receives `(text: String, slots: PackedInt32Array, deadline_us: int)` and returns an Array of numeric Arrays in slot order. Use `Time.get_ticks_usec()` for the deadline. Return an empty array on failure, honor cancellation, and never access scene nodes in a worker. Use the same tokenizer and pooling as during fitting. Replay held-out inputs on the target runtime. A host-supplied vector fit deliberately reports `requires host replay`.

外部运行时只需实现批量导出和游戏内编码两个接口。不要求读取 GGUF，也不会执行模型目录里的脚本。分词、输入前缀、量化和推理设备由宿主掌握，训练和运行时必须一致。新架构若只生成文字，可以在 C# 里用 `new ControlPanel(models).ProposeAsync(request, ControlMode.Auto, 34)`。对比的是有效候选 ID，不比较自由文本相似度。

## Harness and Agent

Use the [batch example](../examples/fit/query.json) from a local Harness. Commands return JSON on standard output. Check both exit status and `ok`. The query command starts a disposable Godot process per batch. In-game calls should use the already loaded addon.

```powershell
python tools/gamecue_fit/fit.py query --engine $engine --kit .artifacts/fit-run/kit --input examples/fit/query.json --budget-ms 34
python tools/gamecue_fit/fit.py evaluate --engine $engine --spec examples/fit/ferry.json --kit .artifacts/fit-run/kit --budget-ms 34 --split test --out .artifacts/replay
```

Harness 可直接通过命令行传 JSON。Agent 可读取 [Skill](../skills/gamecue-integrate/SKILL.md)。每批查询才启动一次临时进程，游戏运行期间直接复用插件。只运行自己信任的 kit，里面包含原生动态库。

<a id="export"></a>
## Windows export / 导出试玩包

The reference exporter targets the included ferry scene. Supply the folder of redistribution notices for your own fitted models. It copies only the fitted model files and profile declared in the manifest. The verifier below expects the ferry scene's labels.

```powershell
python scripts/export_windows.py --engine $engine --tier intent --fit-kit .artifacts/fit-run/kit --licenses $env:MODEL_NOTICES --output .artifacts/player
python tests/verify_specialists.py --player .artifacts/player/GameCueAI.exe
```

这里的导出器面向渡口示例，验证中英文、预览后手动出发、停步与缓存损坏修复。自己的游戏按 [Godot 接入步骤](GODOT-QUICKSTART.md) 导出，把模型的来源、改动和分发许可随游戏保留。

### Reference bundles / 渡口参考包

From a full checkout, `python scripts/package_fitted.py --player .artifacts/player --kit .artifacts/fit-run/kit --engine $engine` verifies the **reference BGE pair**, builds the Windows player and a complete editable Godot project, then tests fresh extractions. This is a reproducibility check for the recorded weights. It deliberately rejects a different model, trained classifier or license inventory. Use the general export command above for other projects or model choices.

Windows export defaults to one thread per fitted encoder. Override it with `--threads 2` to match the earlier training example. Keep the frame budget and device load in your report. [CPU cap measurements](../benchmarks/RESOURCES.md)

拟合包导出默认每个编码器用一个线程。训练命令的两个线程用于复现早期实验。建议在目标设备上比较两档的帧耗时和漏答率。

Windows Full 提供可直接玩的渡口与中英文 BGE 量化模型。Fitted Kit 提供同样配置的可编辑 Godot 工程。玩家包不带训练环境。独立验收使用的模型、原始半精度权重和生成式聊天模型均不随这两包分发。
