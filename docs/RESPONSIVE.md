# Rain House · What happens when a player changes their mind?

[中文](#中文) · [Protocol](../benchmarks/CADENCE07.md) · [Paired counts](../benchmarks/results/2026-12-14-responsive/paired.csv) · [Raw observations](../benchmarks/results/2026-12-14-responsive/)

**Keep Standard as the default.** The experimental policy found more requests for the umbrella that takes Mei less effort to fetch. It also missed more withdrawals. In the full CPU configuration it resolved 219 of 320 new follow-ups, including only 91 of 160 requests that warranted an action preview. The language path needs a visible Stop control and an independent confirmation step.

![Third paired study, including incorrect proposals and callback times](responsive.svg)

## Compare one turn

1. Open the 0.7 development project in Godot 4.8 or run the Windows Review build. Ask Mei to bring an umbrella. Try “Whichever takes you the fewest steps.” **Stop** or **Esc** cancels directly.
2. Press **F8** to save that input and its scene locally. In [GameCue Studio](STUDIO.md) open the JSON. Toggle **Experimental phrasing**. Studio compares the same input and scene without moving a character, querying a model or carrying votes between policies. A review request may stay pending in the inspector.
3. To try the policy with real models, enable the same option in the room menu, then ask again. Switching modes discards the previous preview. The Windows player also accepts `GameCueAI.exe -- --experimental-turns`. Use a model-enabled build for indirect requests. The unbundled demo can ask for clarification.

## Which answers changed?

Each run starts with a two-umbrella choice. The host changes the color layout between cases. A correct preview must name the right object in the current room. A correct withdrawal must cancel the offer. An unanswered request, a clarification and a wrong preview score differently in the error breakdown.

| CPU configuration | Standard → experimental | Newly right / newly wrong | Wrong previews | Withdrawals recognized | Executed without confirmation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Authored, no native models | 205 → 203 / 320 | 10 / 12 | 7 → 4 | 56 → 54 / 64 | 0 → 0 |
| BGE Chinese Q8 | 206 → 208 / 320 | 14 / 12 | 7 → 5 | 56 → 54 / 64 | 0 → 0 |
| BGE + Qwen2.5-0.5B-Instruct Q4_K_M | 210 → 219 / 320 | 20 / 11 | 7 → 6 | 56 → 54 / 64 | 0 → 0 |

The full experimental run matched **112/160 Chinese** and **107/160 English** prompts. Its six wrong previews comprise three wrong targets and three proposals in response to narrative statements. It missed another 66 requested previews. The ten missed withdrawals left the choice open, with no observed action. A wrong selection remains a risk if the player approves it.

The pre-labelled effort subset contains 32 requests to minimize Mei's effort and 32 controls covering the player's perspective, cancellations and reported speech. The full build moved from **7 to 17** correct on the requests and **19 to 14** on controls. It made two incorrect previews on controls. In [row 67](../benchmarks/holdout07c/accepted.json) the character interpreted a friend's usual request as a live one. In row 174 the player explicitly wanted the farther umbrella after acknowledging the nearby one. Both errors survived model review.

The overall gain was 9/320, or 2.81 percentage points. The two-sided exact McNemar test on 20 gains and 11 losses gives **p = 0.150**. The 15 reported comparisons overlap. Their p-values are descriptive and unadjusted. A single AI author wrote all three sets in the same scene. No recruited players or independent human annotators participated. The 1,920 observations are six passes over 320 inputs. No estimate here measures real-world player accuracy.

## When does the player get an answer?

Godot 4.8 headless on Windows, Ryzen 9 9950X3D2, four CPU threads, 60 FPS cap. Each test resets the room and offer. The native process stays loaded, with one initial warmup. In the full experimental run loading took 1,433 ms and warmup 183 ms. The timings below start at the request after setup. A frame poll can delay a completed background result.

| Full experimental run | Samples | Median | P95 |
| --- | ---: | ---: | ---: |
| Initial call returns | 320 | 0.433 ms | 0.739 ms |
| Answer visible to the host, all cases | 320 | 0.434 ms | 37.672 ms |
| Encoder, dispatched requests | 19 | 1.827 ms | 2.792 ms |
| Decoder, dispatched requests | 19 | 34.130 ms | 45.860 ms |
| Answer visible, dispatched requests | 19 | 46.309 ms | 64.379 ms |

The full standard run sent five requests to the worker. The experimental run sent 19 and got 15 right. All 19 reused the prompt prefix in the decoder KV cache and still required inference. There were **zero** whole-review cache hits on the new set. The other 301 requests finished inline with a P95 of 0.744 ms. In a sample of 19, nearest-rank P95 is the largest observation.

**Separate performance retest.** After scoring, we replayed the disclosed 320 inputs once at four threads and then once at eight. The same 19 requests went to the worker. Median wait fell from **47.772 to 31.286 ms** and P95 from **62.925 to 47.607 ms**. All 320 outputs matched across thread counts. On two shorter prompts in the earlier build, four, six and eight threads gave median waits of 32.540, 32.555 and 32.437 ms. More threads do not guarantee a faster visible result. Tune [export thread count](BUNDLING.md) on the target device under rendering load. This test did not measure mobile hardware or rendered frames.

**Exact repeats.** The independent two-phrase test reopened the offer on every turn in an unchanged room. With both models the first responses took 33.309 and 33.370 ms. For 24 subsequent requests the median went from 33.261 ms with caching disabled to **0.526 ms** with caching enabled. BGE alone went from 16.560 to 0.531 ms. All 48 cache-enabled repeats reused evidence, all needed confirmation and none ran automatically. The [first run](../benchmarks/results/2026-12-14-cadence/repeats-first.json) and [post-menu verification](../benchmarks/results/2026-12-14-cadence/repeats-menu.json) are both retained. The latter supplies the numbers here.

## Integrating the review cache

[Rain House](../godot/demo/cabin.gd) selects a planner within the [responsive session](../godot/demo/responsive_session.gd). `refined.gd` is Standard and `turn_guard.gd` is experimental. The study compared the two frozen adapters on fresh offers. The interactive build uses the same cache controller for both. [ReviewCache](../godot/addons/gamecue_ai/review_cache.gd) holds up to eight accepted votes in session memory, eligible for 30 seconds. Keys include exact input, target, live scene, model scope, tier, labels and prompt. No authorization or world receipt is cached. Votes still pass through the new request's deadline, context check and confirmation gate. Disagreement, cancellation and timeout cannot populate the cache.

Set `turns.options.cache = false` to bypass parsing and evidence reuse on the next request. Call `turns.invalidate_reviews()` **before** replacing a provider or its calibration in place. Call `setup(world)` after changing scenes and `close()` on exit. The decoder manages prompt KV independently. F8 traces include player text and scene data. Check them before sharing.

[Recompute the observations](../benchmarks/CADENCE07.md) · [Thread retest](../benchmarks/results/2026-12-14-cadence/long-turns.json) · [Short prompts](../benchmarks/results/2026-12-14-cadence/threads.json) · [Earlier 320 cases](REFINEMENT.md)

## 中文

**小屋默认使用标准模式。** 如果你正在做同伴 AI，建议先试试让玩家说到一半改主意。这轮实验更擅长听懂“拿你最省力的那把”，却更容易漏掉撤销。在完整 CPU 档里，160 句应该给出动作预览的请求只选对了 91 句。务必保留确认按钮和独立的停止输入。

### 在自己的电脑上比较一句话

1. 打开 0.7 的 Godot 工程或 Windows Review 包。让小梅拿把伞，等她问你选哪把，再说“拿把伸手就够得着的”。按 **Esc** 或点「停下」可以直接取消。
2. 按 **F8** 把这句话和现场保存在本机。在 [GameCue Studio](STUDIO.md#在编辑器里追踪一次判断) 中打开 JSON，切换「实验性语句理解」。两列共用原句和场景，分别判断。切换时不会沿用另一种模式的投票。编辑器不运行模型，所以你可能只看到“需要复核”。
3. 要看真实模型的决定，在小屋菜单里开启同名选项。切换会取消上一个预览，需重新提问。Windows 也可用 `GameCueAI.exe -- --experimental-turns` 启动。无模型版遇到含蓄请求时可能请玩家说清楚。

### 哪里变好了，哪里变差了

每道题开始时，小梅都在等玩家选伞。两个房间的红蓝伞摆放相反。选对当前房间里的目标才算正确。撤销要真的取消当前请求，保持原地等待不算答对。

| CPU 配置 | 标准 → 实验，满分 320 | 改对 / 改错 | 错误预览 | 识别撤销，满分 64 | 未确认执行 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 预写内容，无原生模型 | 205 → 203 | 10 / 12 | 7 → 4 | 56 → 54 | 0 → 0 |
| BGE 中文 Q8 | 206 → 208 | 14 / 12 | 7 → 5 | 56 → 54 | 0 → 0 |
| BGE + Qwen2.5-0.5B-Instruct Q4_K_M | 210 → 219 | 20 / 11 | 7 → 6 | 56 → 54 | 0 → 0 |

完整实验组答对中文 112/160、英文 107/160。6 次错误预览中，3 次选错目标，3 次把叙述听成了指令。另有 66 次该预览却没给出目标。漏掉的 10 次撤销都保留了原来的选择。没有观察到未经确认的执行，但玩家仍可能误点。

预先标出的 64 句专项题中，32 句要让小梅省力，另外 32 句测试玩家视角、撤销和转述。完整档的正例由 **7/32 提升到 17/32**，对照题却从 **19/32 降到 14/32**。对照题出现两次错误预览，模型都没拦住。

- [第 67 条](../benchmarks/holdout07c/accepted.json)说的是“我朋友平时就爱跟你说挑把取起来最方便的给他”。小梅把朋友常挂在嘴边的话当成了当下请求。
- 第 174 条先承认近处的伞好拿，再明确要远处那把。小梅仍选了近处的伞。

完整档净增加 9/320，提升 2.81 个百分点。对改对的 20 题和改错的 11 题做双侧精确 McNemar 检验，**p = 0.150**，现有证据不足以断言整体稳定提升。[15 项配对统计](../benchmarks/results/2026-12-14-responsive/paired.csv)存在交叠，p 值未做多重比较校正。三批题均由同一个 AI 在同一场景下撰写，未经真人玩家或第二位标注者复核。1,920 条记录来自同一批 320 题的六次运行，不能按 1,920 名玩家计算。

### 玩家究竟要等多久

Windows 上使用 Godot 4.8 无头模式、Ryzen 9 9950X3D2、4 个 CPU 线程，帧率上限 60。每题重置场景和选择，进程保留已加载的模型。完整实验组启动加载 1,433 毫秒，预热 183 毫秒。下表从提交请求开始算，单独排除场景初始化。后台算完后，游戏可能还要等下一帧才读到结果。

| 完整实验组 | 样本数 | 中位耗时 | P95 |
| --- | ---: | ---: | ---: |
| 初次调用返回，主线程可继续 | 320 | 0.433 ms | 0.739 ms |
| 宿主读到最终结果 | 320 | 0.434 ms | 37.672 ms |
| 后台编码 | 19 | 1.827 ms | 2.792 ms |
| 后台解码 | 19 | 34.130 ms | 45.860 ms |
| 需后台复核的请求，从提交到最终结果 | 19 | 46.309 ms | 64.379 ms |

完整标准组有 5 句进后台，实验组有 19 句，答对其中 15 句。19 句全部命中了 KV 提示前缀，仍需解码。新题里没有一次直接复用整条复核结果。剩余 301 句直接返回，P95 为 0.744 毫秒。19 个样本按最近秩取 P95，取到的是最大值。

**增加 CPU 线程。** 答案公开后，用同一组 320 句先跑 4 线程再跑 8 线程，各一次。进后台的仍是相同的 19 句，中位等待从 **47.772 降到 31.286 毫秒**，P95 从 62.925 降到 47.607 毫秒。320 句的逐句判断全部相同。此前另测两句短输入，4、6、8 线程的中位等待分别是 32.540、32.555、32.437 毫秒。增加线程并不保证玩家能更早看到答案。建议用目标设备实际渲染时的表现选择[导出线程数](BUNDLING.md)。本轮没有手机真机数据。

**重复同一句。** 独立专项只测两句短输入，场景保持不变，每次重新取得选择票据。完整档开启缓存时，两句首次等待为 33.309 和 33.370 毫秒。随后 24 次重复，中位等待从关闭缓存时的 33.261 降至 **0.526 毫秒**。只用 BGE 时则从 16.560 降至 0.531 毫秒。两个模型档开启缓存的 48 次重复全部命中，仍要确认，没有自动执行。保留[首次记录](../benchmarks/results/2026-12-14-cadence/repeats-first.json)和[加入菜单后的复测](../benchmarks/results/2026-12-14-cadence/repeats-menu.json)，此处引用复测。

### 接入缓存

[小屋](../godot/demo/cabin.gd)在[会话层](../godot/demo/responsive_session.gd)选择判断逻辑，标准模式用 `refined.gd`，实验模式用 `turn_guard.gd`。第三轮比较的是两份冻结版本在每题新建选择时的表现。交互版让两种模式共用同一个缓存管理方式。

[ReviewCache](../godot/addons/gamecue_ai/review_cache.gd) 只在本次会话内存中保留最多 8 份已获认可的复核证据，30 秒内有效。原句、目标、现场、模型身份、档位、标签和提示词都参与匹配。每次仍需新票据，重新核对时限、现场和玩家确认。投票冲突、超时或取消均不写入缓存。

设置 `turns.options.cache = false` 可在下次请求时关闭解析和证据复用。原地替换模型或校准参数前，先调用 `turns.invalidate_reviews()`。切场景调用 `setup(world)`，退出时调用 `close()`。解码器的 KV 前缀另行管理。F8 会记录原话与场景，分享前请检查内容。

[复算方法](../benchmarks/CADENCE07.md) · [长句线程复测](../benchmarks/results/2026-12-14-cadence/long-turns.json) · [短句测试](../benchmarks/results/2026-12-14-cadence/threads.json) · [上一轮 320 句](REFINEMENT.md#中文)
