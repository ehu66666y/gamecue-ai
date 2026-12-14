# GameCue AI 0.6.1 · Godot Asset Store

**Submission draft / 上架材料草案** · Ehu Dynamics · 14 December 2026

![Morning Rain, promotional illustration for GameCue AI](brand/store-en.jpg)

## Listing fields / 商店字段

| Field | Suggested entry |
| --- | --- |
| Publisher / 发布者 | Ehu Dynamics |
| Author / 作者 | [LSM](https://github.com/ehu66666y) |
| Asset name / 名称 | GameCue AI – Offline NPC Dialogue and Character Habits |
| Publisher URL slug / 发布者短名 | `ehu-dynamics` |
| Asset URL slug / 资产短名 | `gamecue-ai` |
| Type / 类型 | Addon |
| Price / 价格 | Free |
| License / 许可 | Apache-2.0 · Copyright 2026 LSM |
| Version / 版本 | 0.6.1 |
| Minimum Godot / 最低版本 | 4.8 · tested with Godot 4.8 stable on Windows x64 |
| Tags / 候选标签 | Dialogue, NPC, GDScript, AI, Animation, Tools |
| Source / 源码 | [ehu66666y/gamecue-ai](https://github.com/ehu66666y/gamecue-ai) |
| Support / 问题反馈 | [Issue tracker](https://github.com/ehu66666y/gamecue-ai/issues) |
| Version ZIP / 上传文件 | `GameCueAI-Godot-Store-0.6.1.zip` |
| AI usage / AI 使用 | Yes · use the disclosure below |

## English listing

### Summary

Build offline NPC conversations, interruptible requests and character habits in Godot. Try a bilingual scene with no model download.

### Description

Ask Mei for an umbrella. Before you pick one, ask what’s for breakfast. Then say “The one closer to you.” She still knows which request is open. Swap the umbrellas before confirming and she’ll ask you to choose again.

GameCue AI is a GDScript addon for games that need dialogue to work alongside a changing world. The included scene, **Morning Rain**, uses authored English and Simplified Chinese options. It checks an umbrella’s identity and position before handing it over. You can see the rack count drop and the item appear in your bag. Press **Stop** or **Esc** to cancel a pending request.

- Keep a request open through a short aside. Resolve “nearer” from the speaker’s current view.
- Filter what each NPC can observe. Preview an action, recheck the target, then record the outcome after the game verifies the effect.
- Give characters familiar habits with game events, tags, cooldowns and motion cues. For example, let a familiar visitor get a nod while a busy keeper only glances up. Your game decides what to remember and which animations to play.

**Start in a blank Godot 4.8 project.** Enable GameCue AI under Project Settings → Plugins. Open `res://addons/gamecue_ai/examples/first_scene/first_scene.tscn` and press **F6**. Switch between English and Chinese in the top right. Chinese text uses the system’s CJK fonts.

The ZIP contains the addon, the scene and its source, plus the readme and license notices. After installation the example runs offline with no account, API key, server, model weights or native extension. Image and video generation remain off. Developers can connect their own providers separately.

The motion interfaces also support experiments with a developer’s simulated character. The game or simulator interprets event IDs and animation values. This package provides no physical robot control, joint commands or device drivers.

### Version notes

0.6.1 adds a standalone addon ZIP and **Morning Rain**, a bilingual playable example. Try the breakfast interruption, swap positions, cancel a request and verify a handoff from one scene.

In the separate [demo project](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-demo-0.6.1.zip), try Rain at Pier 7. A tiny local classifier suggests whether to help a visitor. The same signal can tilt an umbrella, trigger a nod or draw a glance. Block the view or occupy both hands and watch the suggestion and gesture diverge.

## 中文商店文案

### 简介

在 Godot 里编写能接住插话、认清眼前物品的 NPC 对话，也能为角色设定小习惯。内置中英双语场景，安装后离线运行，无需下载模型。

### 详细说明

渡口下起雨。你向小梅借伞，她问你想要哪一把。先插一句「早餐吃什么？」，再说「离你近的」。她还记得你在借伞。此时若交换两把伞的位置，原来的确认就会被拦下。重新选好并确认，伞架上少一把，背包里多一把。

GameCue AI 是一套 GDScript 插件。内置的《渡口晨雨》使用预设的中英文对话选项。点伞面可以直接改选，点「停下」或按 **Esc** 可以取消还没完成的请求。

- 插话时保留原来的请求，继续对话时按角色眼前的位置判断远近。
- 游戏先过滤角色能感知的物体。动作先预览，确认时复查目标，实际效果通过游戏核验后才记为成功。
- 开发者用事件、标签、冷却时间和动作提示编排角色习惯。例如见到熟客时点头，忙着收伞时只抬眼看一下。是否记住经历、怎样播放动画，都由游戏决定。

**空白工程即可试玩。** 在 Godot 4.8 的「项目设置 → 插件」启用 GameCue AI。打开 `res://addons/gamecue_ai/examples/first_scene/first_scene.tscn`，按 **F6**。右上角可切换中英文，中文显示使用系统已有的中文字体。

商店 ZIP 包含插件、场景源码、说明和许可文件。安装后运行示例无需联网、账号、密钥、服务器、模型权重或原生扩展。图片和视频生成默认关闭。开发者可另行接入自己的推理服务。

具身方向面向仿真实验。开发者可把事件 ID 和动画数值交给虚拟角色，由仿真端自行解释。本包不提供实体机器人控制、关节指令或硬件驱动。

### 版本说明

0.6.1 新增独立商店插件包与《渡口晨雨》双语场景。一个场景即可验证插话、交换物品位置、撤销请求和实际交付。

另一个场景在[完整示例工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-demo-0.6.1.zip)的 `habits/habits.tscn`。旅客抱着箱子回头，一个小型分类器判断是否适合提示帮忙。小梅可以把伞偏过去、点头或看一眼。遮住视线、让双手腾不开，再比较模型判断和最后的动作。

## AI usage disclosure / AI 使用披露

**English.** LSM developed GameCue AI with generative AI assistance. AI tools helped draft and revise portions of the GDScript implementation, scene layout, procedural drawing code, sample dialogue, documentation and automated tests. Generative AI was also used for promotional artwork. The gameplay screenshots were captured from the running Godot scene. The example uses fixed, editable choices and does not call a generative model at runtime.

**中文。** GameCue AI 由 LSM 开发。生成式 AI 辅助编写和修改了部分 GDScript 代码、场景布局、程序绘图代码、示例对白、文档与自动化测试，并参与制作宣传插画。实机截图直接取自运行中的 Godot 场景。示例使用可编辑的预设选项，运行时不调用生成式模型。

## Media / 图片与配文

![Mei highlights the nearer umbrella while both remain on the rack.](brand/first-en.png)

**Screenshot 1 — A choice is still a preview.** Mei highlights the nearer umbrella. There are two on the rack and none in the player’s bag.

![小梅在渡口等玩家确认手边的朱红伞，两把伞都还在架上。](brand/first-zh.png)

**实机图 2 · 换语言，保留选择。** 小梅等你确认手边的朱红伞。现在换位，旧选择就不能直接交付。

| Use / 用途 | Files / 素材 | Prepared size / 实际尺寸 |
| --- | --- | --- |
| Publisher artwork / 图标 | [PNG](brand/gamecue.png) · [SVG source](brand/gamecue.svg) | 512 × 512 PNG |
| Store artwork / 商店宣传插画 | [English](brand/store-en.jpg) · [中文](brand/store-zh.jpg) | 1280 × 720 JPEG |
| Gameplay / 场景实机截图 | [English](brand/first-en.png) · [中文](brand/first-zh.png) | 1280 × 720 PNG |
| Repository social preview / 仓库分享封面 | [English](brand/cover-en.jpg) · [中文](brand/cover-zh.jpg) | 1280 × 640 JPEG |

## Release checks / 提交前核对

1. Build from the release checkout and test a fresh install. The store ZIP begins with `addons/gamecue_ai/`. Keep the full developer kit, model bundles and promotional files separate. 提交商店专用包，避免把整个仓库或完整项目当插件上传。

   ```powershell
   python scripts/store_addon.py --output .artifacts/GameCueAI-Godot-Store-0.6.1.zip
   python tests/store_addon.py --engine $engine
   python tests/store_addon.py --engine $engine --screenshots .artifacts/promo061
   ```

   Use a new output path and an installed Godot 4.8 console executable for `$engine`. The last command opens a graphical render and writes both PNGs. The test installs a fresh ZIP into a temporary project, checks plugin registration and runs the scene directly. The Windows graphical replay passed 74 checks across both languages. This covers the bundled example.

2. Verify the chosen publisher and URLs, repository [license](../LICENSE), [notice](../NOTICE), [addon readme](../godot/addons/gamecue_ai/README.md) and the public source revision. Keep the English copy alongside any translation. Use the [Godot 4.8 submission guide](https://docs.godotengine.org/en/4.8/community/asset_store/submitting_to_asset_store.html) to review the settings, media and version fields. If an icon URL is requested, verify that the published tag serves this PNG before entering the link. 图片表中列的是本次素材尺寸，上传时再核对表单的裁切预览与格式限制。

   `https://raw.githubusercontent.com/ehu66666y/gamecue-ai/v0.6.1/docs/brand/gamecue.png`

3. Enter the disclosure in the store’s AI field, including both code and artwork. The [official FAQ](https://docs.godotengine.org/en/4.8/community/asset_store/faq.html) covers edited AI-assisted material too. 请发布者核对披露范围，并阅读 [Godot Asset Store 服务条款](https://store.godotengine.org/terms/)。最终发布和送审由发布者在 [Godot Asset Store](https://store.godotengine.org/) 操作。本页仅准备材料。
