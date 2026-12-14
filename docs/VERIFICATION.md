# Verification record / 验收记录

## 0.7 development · Fourth build / 第四轮 · 2026-12-14

- **Unity 2022.3.62f2c1 on Windows x64.** The Unity compiler built the SDK, scene components, editor panel, Harbor and editor test. Mono ran the managed checks and 71 scoped checks. In a separate host using Unity's 64-bit embedded Mono, 23 checks exercised the [native bridge](../native/unity_binding.cpp) with local BGE and Qwen, including cancellation, recovery and disposal. One final run took 3,208 ms to open, 9 ms to select the price intent and 180 ms for the generated ferry reply. These are single observations. The editor stopped before importing the test project because no valid license was available. Play, Player, IL2CPP and mobile remain unverified.
- **Godot 4.8.** 140 scope checks, 94 adaptive checks, 65 Studio checks and 278 scoped session checks passed. After fresh extraction, Intent 4T and Review 4T/8T passed 69 standard, 69 responsive and 71 scoped checks per ZIP. The three exports have matching digests for 51 compiled scripts and 21 data files. The [320-input study](SCOPE.md) used four threads. See [raw rows](../benchmarks/results/2026-12-14-scope/). No quality gate has been relaxed.
- **Unity 实测边界**。五个程序集编译通过。Mono 跑过 71 项指令检查和一套托管回归。另用 Unity 自带的 64 位嵌入式 Mono 跑过 23 项真实模型与原生桥检查。末次加载 3,208 毫秒，船费意图选择 9 毫秒，生成「船票两文钱。」180 毫秒。单次记录无法代表稳定延迟。编辑器因许可在导入前退出。尚未验证 Play、导出游戏、IL2CPP 或手机。
- **Godot 实测边界**。单 BGE 四线程和完整双模型四、八线程三个 Windows 压缩包逐个解压，每档通过 209 项检查。三档中的 51 个编译脚本和 21 份数据摘要一致。[第四轮新题](SCOPE.md#中文)单独以四线程测量，准确率目标仍未达到。

## 0.7 development · Third build / 第三轮 · 2026-12-14

- Windows x64, Godot 4.8 headless. The clean store project passed 75 checks. The session tests passed 179 standard and 278 experimental checks. The latter include the former. Studio passed 65 checks. The in-game trace test includes a mode change and stale-click rejection.
- Local Windows Review exports with four and eight CPU threads passed the model-backed room checks in both modes. The packaged model manifests differ only in thread count. The same 49 compiled scripts and 21 runtime data files were compared in both exports.
- [Third study](RESPONSIVE.md) covers 320 new synthetic cases. The two-phrase repetition test and post-disclosure thread comparison answer separate performance questions. No mobile or rendered-frame claim follows from these runs.

Windows x64 上用 Godot 4.8 无头验证。商店包空项目通过 75 项，标准会话 179 项，实验会话 278 项（包含前者），Studio 65 项。4、8 线程 Windows Review 成品都跑过标准和实验模式的真实模型检查，两份包内的 49 个编译脚本与 21 份运行数据一致。详见[新题与延迟](RESPONSIVE.md#中文)。本轮未测手机或实际渲染帧率。

## [0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.1) · 2026-12-14

- Windows x64, Godot 4.8 stable. The store archive passed **74** checks in a fresh project with graphical replay. The 68 headless checks are a subset. The existing scene and bridge suite passed. The two isolated cue pack runs checked 543 and 544 assertions.
- In the [habit scene](https://github.com/ehu66666y/gamecue-ai/tree/v0.6.1/examples/habits), three fixed pairs yielded scores of **2.692, −1.527 and −1.387** against a 0.50 cutoff. Only the first offered help. Both language runs compare the exposed decision to the uninstrumented classifier. Tests cover veto, occlusion, prompt expiry, cooldown, interruption and reset. Scores are decision values. Three deterministic inputs cannot estimate accuracy.
- [Offline browser test](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/tests/playground.py) ran the packaged HTML from disk in headless Microsoft Edge with software WebGL support, offline mode and request logging. Four scenes × two languages loaded with no external request or console error. The test clicks the umbrella and help controls and compares fixed UI regions. The native Godot tests separately assert state. No browser speed claim follows from this test.
- .NET Release passed 50/50 groups. Python integration passed 15/15. The charts use the original v0.6.0 observations. No new Windows inference build, mobile hardware, commercial game integration or physical robot was tested in this release.

在 Windows x64 的 Godot 4.8 空工程里，商店包通过 74 项图形检查，包含 68 项无头检查。浏览器包实测四个场景各两种语言，离线运行期间未向外发出请求。三组模拟行为的得分用于确认模型和宿主的判断过程，不能用来估算真实玩家准确率。本版没有重测 Windows 大模型、手机、商业游戏或实体机器人。

## [0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.0) · Release / 正式版 · 2026-12-13

- .NET Release built without warnings or errors. All 50 groups passed. Unity 2022.3 managed compilation and Mono checks passed. Unity Editor play mode could not run because the local editor reported no valid license. No physical phone tests.
- Godot 4.8 ran the bilingual UI, 237 existing checks, 230 interaction checks and 52 new [companion checks](../godot/tests/companions.gd). The latter include 100 concurrent claimants processed on the game thread and one verified handoff.
- Windows Full, Fitted Kit and Review passed fresh extraction tests. Review used the Chinese BGE encoder and Qwen2.5-0.5B Q4_K_M. Its isolated verifier reported 1,435 ms on first load, 1,222 ms on cache reuse and 1,318 ms after intentional model-cache damage. These are startup observations from one sequence.
- Additional Godot checks passed for the session and saves (52), navigation (57 per physics backend), learned help and modifiers (42), and the crowd (19). Isolated projects ran 543 and 544 cue pack assertions, including malformed inputs. The two gameplay archives and editable kit were re-exported after a leaked popup during early scene changes was fixed.
- [110 句独立口语测试](SESSION.md)首轮 79/110，早期适配器同题 42/110，误提议一次，未确认执行零次。三档的 1,980 条观测可复算。另有[百人实机帧时间](CROWD.md)、[行为数据](BEHAVIOR.md)和[导航适用范围](NAVIGATION.md)。常规 CI 对记录做复算，未重跑 Windows 图形与模型。
- [新题首测](../benchmarks/TURNS.md)严格命中 29/32。修正后同题 32/32。仅凭预写逻辑为 24/32。无附加权重时仍可回答预设早餐问题和处理明确指代。参见[接入](COMPANIONS.md)。

## [0.5.0 · Release / 正式版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.5.0) · 2026-12-13

Eight packages use the code at [eaecb7c](https://github.com/ehu66666y/gamecue-ai/commit/eaecb7ca0f3f95633820cbf909f5fcff28e67c7b). The source archive adds only release documentation. 8 个验收包对应上述代码，独立源码包只另含三份文档的发布更新。

- 49 managed test groups, 15 process tests, five bundle tests, seven fit tests, six motion tests, three draft tests and nine reference packaging tests passed. The .NET build had no warnings. Unity 2022.3 compilation and the existing Mono smoke suite passed. The new Unity scene component has not been tested in Editor play mode.
- Godot 4.8 passed 237 existing project and bridge checks including the return link, 230 [interaction checks](../benchmarks/CABIN.md) and a separate bilingual UI scenario. The 21-step save and obstruction replay produced identical logs across two runs.
- Fresh extractions of both Windows bundles exercised the local BGE shortlist using “给我拿件雨具” and “Hand me some rainwear”. The original ferry, first launch, cached launch, repair and blank-project tests passed. Those two model phrases were used during development.
- [第二组语句](../benchmarks/cabin-followup.json)的新口令命中 28/32。两次误建议、两次遗漏。Windows 玩家包使用 CPU。未验证手机或主机性能。2D 小屋演示受阻和交付，尚未验证大型关卡导航、跨进程存档事务或真实设备。

## [0.4.0 · Release / 正式版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.4.0) · 2026-12-13

- .NET Release build had no warnings or errors. 48 managed test groups, 15 integration tests and five bundle tests passed. Unity 2022.3 compilation and Mono managed checks passed. Unity Editor play mode was not exercised.
- Godot 4.8 headless passed 236 checks across eight groups. Separately, the [night replay](../benchmarks/SPECIALISTS.md#runtime-follow-up--运行时复测) checked 72 recorded suggestions. A locked door retained its identity. The demo rechecks access at confirmation.
- Python checks passed for fitting (7), motion (6), Windows CPU limits (3) and reference packaging (8). The transfer protocol still verifies 33 frozen inputs. [Resource data](../benchmarks/RESOURCES.md) includes failures.
- Windows x64 Full and Fitted Kit passed fresh extraction checks with local BGE encoders. The player tested bilingual requests, same-vector fallback, blocked inn, manual movement and recorded gestures. The kit ran in a blank project and the included scene.

8 个发行包对应 [5b9075e](https://github.com/ehu66666y/gamecue-ai/commit/5b9075ef0401485e34d3fa152642602ed081dd3a) 的代码。源码包仅增加三份文档的发布说明，验收数据均来自开发机。玩家端 CPU 推理，显卡仅用于开发期训练。尚未验收手机、Unity 编辑器实玩、真实机器人或开放环境交互。现有示范动作数据为人工构造的曲线。[三版规划与十二项架构评审](INTERACTION-ROADMAP.md)中的后续功能均待验证。

## [0.3.0 · Release / 正式版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0) · 2026-12-13

The three Windows x64 ZIPs match the hashes in the [benchmark archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.3.0/GameCueAI-benchmarks-0.3.0.zip). All were tested after fresh extraction. The media contract used deterministic in-process and loopback providers. These tests did not run image or video generation models, a phone build or a Unity editor play session.

以下为本地源码导出结果。三个 Windows ZIP 都在独立临时目录解压实测。媒体只测了进程内和回环适配器，未运行图像或视频生成权重。未实测手机或 Unity 编辑器内移动。

| Check / 检查 | Observed / 结果 |
| --- | --- |
| .NET 10, Python and Unity | 32 managed groups, 15 process integration tests, 5 bundle tests. Unity 2022.3 compiler + Mono verified the SDK and compiled the NavMesh sample. |
| Godot 4.8 | Fresh plugin install, authenticated bridge, character physics, stop before completion, target removal, late callback, English and Chinese UI. |
| Windows offline / 纯离线 | Manual movement and item-name search work. Automatic control chooses stationary fallback. |
| Windows intent / 语义版 | BGE small zh v1.5 Q8_0 returned umbrella, lamp and ticket IDs. A stable-upgrade query had no inventory match. Quest menu, captions, missing material and letter hint matched. |
| Windows generate / 生成版 | Qwen2.5 0.5B Q4_K_M answered the fare question in both languages. Movement and search were capped at intent. Both model builds passed cache reuse and repair. |
| [Stop regression / 停步对照](COMMAND-CHECKS.md) | Current guide, 4 wrong moves without the phrases, 0 with them on 16 known cases. On the 30 later examples, 23 matched, 6 missed movement and 1 triggered an unintended move. [Raw data / 原始记录](https://github.com/ehu66666y/gamecue-ai/tree/main/benchmarks) |

## 0.2.1 · Published / 公开版

**GameCue AI 0.2.1 · 2026-12-13 · Windows x64 · Godot 4.8 stable · llama.cpp b13171, CPU, 4 threads**

The Windows builds were exported and tested from fresh ZIP extractions. Both reference GGUF files ran inside Godot. No separate inference service was started for the player tests. The test harness created disposable data directories. Timings below measure background model preparation after the scene is ready, excluding OS process startup. They describe one run on this development desktop, not a mobile benchmark.

Windows 玩家版已从新解压的 ZIP 实测。两种默认 GGUF 都在游戏进程内运行，玩家验收没有启动独立推理服务。以下为本机一轮结果，时间从测试场景开始等待后台模型到就绪为止，未计入系统启动进程和创建游戏窗口的时间。开发机 CPU 为 AMD Ryzen 9 9950X3D2，实际结果随硬件和磁盘状态变化。

## Windows player builds / 玩家包

| Package / 版本 | ZIP bytes / 字节 | First / 首次准备 | Cached / 再次准备 | Repair / 破坏缓存后 |
| --- | ---: | ---: | ---: | --- |
| `GameCueAI-Windows-0.2.1.zip` | 551,032,045 | 1,401 ms | 1,222 ms | 1,290 ms，生成模型复用，向量模型重新提取 |
| `GameCueAI-Windows-Intent-0.2.1.zip` | 73,446,071 | 97 ms | 83 ms | 158 ms，向量模型重新提取 |
| `GameCueAI-Windows-Offline-0.2.1.zip` | 37,944,966 | 无模型 | 无模型 | 没有模型缓存 |

`tests/verify_player.py` checks the selected tier, output, semantic route, extracted file count, SHA-256 after repair and cache reuse. Generated text is sampled and may differ on another run. The game itself does not run this test or log player questions during normal play.

- 新解压的完整版第一次启动自动提取两个模型。第二次均为 `cached`。在临时测试目录内破坏向量文件开头的四个字节、保持总长度不变，第三次启动时校验发现损坏，重新提取后文件摘要一致。
- 真实问答样本为「渡一次船要多少钱？」→「两文。」和 “How much is the fare?” → “The fare is two coins.”。强制 `intent` 后两种语言都命中 `fare`，强制 `offline` 后使用各语言包的保底台词。
- 中文语义样本中「我想赶最早的船」「票价多少？」「我想住店」分别命中 `time`、`fare`、`inn`。「今天下雨吗？」没有命中。英文问价与示例标签一致，其他英文改写和跨语言召回率没有做统计评测。
- 0.2.0 另测了同目录模式与图形进程，0.2.1 保留相同的推理实现。对同目录完整版的临时副本移除生成模型，自动转到 `intent`。两份权重均缺失时状态显示失败，仍可用 `offline` 回答。该模式不会复制权重到缓存。
- 另外启动了非 headless 的 Windows 图形版，生成了两份缓存，采样时游戏进程拥有的 TCP 端点与子进程均为 0，正常退出码为 0。这是一次运行采样，未做全程网络抓包。README 的两张图片来自实际 Godot 示例场景。

## Developer checks / 开发检查

| Area / 项目 | What passed / 已验证 |
| --- | --- |
| .NET 10 / .NET Standard 2.1 | Release 构建 0 警告、0 错误，22 组测试通过。包括可换后端、语言字段、清单与文件摘要检查、路径限制、取消、并发、超时和降级 |
| CLI / HTTP | 11 项集成测试通过。使用隔离回环测试服务验证协议、认证、限制、计时和故障情形 |
| Godot | 63 项检查通过，另有新工程自动加载检查。覆盖按钮、语言切换、非法内容校验、取消、未连接服务与认证桥接。桥接用测试后端，真实 GGUF 由上方导出游戏单独验证 |
| Python | 5 项打包测试通过，包括分块复制、替代格式、失败不发布半成品、中英文事件一致性，以及 Apache-2.0 原文与 LSM 署名的一致性 |
| OpenAPI | 以 JSON Schema 2020-12 校验 5 个示例包与 6 份真实中英文回复 |
| Godot ZIP | 插件包在空工程自动注册并读取两份内容包。独立示例 ZIP 重新导入后 29 项本地检查通过 |
| Unity 2022.3 | 使用配套 C# 编译器编译核心、Harbor 示例及编辑器检查代码。Mono 验证预写、调度、超时和意图匹配。未运行需要有效许可的 Unity Editor 场景或 LLMUnity 原生推理 |

## Limits / 未验证范围

The repository includes a Godot Windows native implementation, a portable managed interface and a separate optional development bridge. Android, iOS, macOS and Linux player builds, Unity native inference, broad multilingual quality, long sessions, code signing and store distribution remain unverified. See [GitHub Actions](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) for CI results.

尚未完成手机、其他桌面平台的原生玩家包与真机测试，Unity 端未提供同等的原生加载器。没有做大规模多语言准确率评估、长时功耗测试、代码签名或商店发布。GitHub Actions 已配置，本地验证不能替代远端矩阵运行。复测参见[构建步骤](../CONTRIBUTING.md)和[玩家包导出步骤](BUNDLING.md)。
