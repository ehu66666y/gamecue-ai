# GameCue AI · Offline playground / 离线试玩

These five deliberately small teaching examples isolate one interaction at a time. Test on your own scenes and devices before choosing a frame budget or accuracy target.

Extract the ZIP and open **index.html** in a desktop browser with WebGL 2 and WebAssembly. The file contains the Godot 4.8 single-threaded runtime, five scene entry points, an embedded CJK font and the game data. Keep the notices when redistributing. No installation, account, server or model download is needed. Changing the header tab or language reloads the game. Save data is temporary. The numerical observations in the project benchmarks were collected on other builds.

1. **Morning Rain** — borrow an umbrella, ask about breakfast and choose the nearer umbrella. Swap the positions before confirming. Watch the old selection get rejected. Pick again.
2. **Rain Shelter** — a bamboo blind blocks Mei's view. Press W and let the blind rise, then P to preview and C to confirm. Press Esc within 2.4 seconds to cancel. Try withdrawing permission with H. The host checks sight and permission separately. This scene uses rules and 2D ray queries.
3. **Character habits** — compare a visitor looking back after a failed attempt with someone just pausing. Switch the habit, block the view or occupy the character's hands. Compare the model score with the final gesture. Replay during the five-second cooldown.
4. **Rain House** — try the same question after moving an object. Use explicit choices to recover if the rule set misses your wording.
5. **Rain Market** — click to ring the bell, use Space for rain, right-click to interrupt. The crowd uses game events.

Press **L** in Rain Shelter to hear the bell. The single file embeds the two Godot audio worklets for offline playback. The first input may be needed to enable audio in the browser. The on-screen observation still works with the sound muted.

The local help classifier scores short **simulated** event sequences. The host controls visibility, pose and cancellation. The umbrella choices use authored replies and geometry. This archive contains no GGUF encoder, text generator or native bridge. For local language inference see [Windows Intent and Review](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0).

## 中文

这五个场景都是刻意简化的教学示例，一次只演示一种交互。正式接入时，请在自己的关卡和设备上复测耗时与识别正确率。

完整解压，双击 **index.html**，使用支持 WebGL 2 和 WebAssembly 的桌面浏览器。单个文件内嵌 Godot 4.8 单线程运行时、中文字库和场景数据。切换顶部场景或语言会重新开始，存档只在本次运行期间有效。转发请保留随包许可。

1. **渡口晨雨** — 先借伞，插一句早餐，再选离同伴近的那把。确认前交换伞的位置，看看旧选择为什么不能继续。重新选一次。
2. **雨亭** — 竹帘挡住了小梅的视线。按 W，等帘子升起，再按 P 预览、C 确认。2.4 秒内按 Esc 可以撤销。还可按 H 收回许可，观察角色看得见伞却不能拿的情况。场景用规则和 2D 射线查询演示。
3. **角色习惯** — 比较“受阻后回头”和“停一停再回头”。切换习惯、遮挡视线或占住双手，观察分类器分数和角色最终反应。五秒内重放，看看冷却如何阻止重复动作。
4. **雨屋** — 交换物品位置后再问一次。措辞超出规则范围时可以用明确选项继续。
5. **雨市** — 单击摇铃，空格降雨，右键打断。人群响应游戏事件。

在雨亭按 **L** 可听铃声。网页内嵌了 Godot 的两个音频处理脚本，离线也能播放。浏览器可能要等第一次操作后才允许发声。静音时仍能从屏幕观察角色的反应。

小分类器读取的是模拟事件。视线、姿态和打断权限掌握在游戏手里。借伞示例使用预写台词与空间计算。浏览器包不带大语言模型或原生推理桥，仓库性能数据来自其他构建。要试真实语言模型，请下载 [Windows 语义版或复核版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0)。

## Rebuild from the repository

Use Python 3.11+, Godot 4.8 stable and the official export templates. Place the templates and both Godot notices under the filenames in [native/sources.json](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/native/sources.json). The release builder verifies hashes, including the unmodified 2014–2020 Noto Sans SC regular font distributed under SIL OFL 1.1. It makes a temporary copy to supply font fallbacks on the web. To use a different font, review its license, update the pinned hash and notice, and recheck both languages.

```powershell
python scripts/package_playground.py --engine $engine --templates .artifacts/vendor/windows.tpz --font $font
python tests/playground.py dist/0.8.0/GameCueAI-Playground-0.8.0.zip
```

The optional browser test uses an existing Playwright for Python installation and Microsoft Edge. The standard SDK build does not need either tool.
