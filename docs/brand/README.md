# GameCue AI · Ehu Dynamics

| Credit / 署名 | Name / 名称 |
| --- | --- |
| Product / 产品 | GameCue AI |
| Publisher / 发布者 | Ehu Dynamics |
| Author / 作者 | [LSM](https://github.com/ehu66666y) |
| GitHub | [ehu66666y/gamecue-ai](https://github.com/ehu66666y/gamecue-ai) |

[Release 0.8.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0) · [Godot listing copy](../LAUNCH.md) · [English article](../experiments/110-turns.md) · [中文实验复盘](../experiments/110-turns.zh-CN.md)

## Short description

GameCue AI helps games and embodied simulations respond on the device. A companion hears a bell behind a blind. The sound tells her very little. She can only pick the umbrella once she sees it. The deliberately small scenes teach how to pass observations between the engine and local models, cancel requests and decide when to ask for help. Test your own workload before deployment.

## 简介

GameCue AI 让游戏和具身智能仿真在端侧处理请求。竹帘后响起一声铃，小梅只能听见声音。等帘子升起、看清了伞，她才能选中它。这些场景刻意做得简单，方便开发者学会传递观测、打断动作和按需调用模型。真实应用还需拿自己的数据测量。

## Media / 素材

| Use / 用途 | English | 简体中文 | Pixels |
| --- | --- | --- | --- |
| Social cover / 分享封面 | [JPEG](cover-en.jpg) | [JPEG](cover-zh.jpg) | 1280 × 640 |
| Store illustration / 商店插画 | [JPEG](store-en.jpg) | [JPEG](store-zh.jpg) | 1280 × 720 |
| Morning Rain / 渡口晨雨实机 | [PNG](first-en.png) | [PNG](first-zh.png) | 1280 × 720 |
| Rain Shelter / 雨亭实机 | [PNG](shelter-en.png) | [PNG](shelter-zh.png) | 1280 × 720 |
| Character habits / 角色习惯实机 | [PNG](habit-en.png) | [PNG](habit-zh.png) | 1000 × 600 |
| GameCue AI mark / 项目标识 | [SVG](gamecue.svg) | [PNG](gamecue.png) | 512 × 512 PNG |

![A visitor with a crate and Mei on the pier. Gesture suggestions are visible below the scene.](habit-en.png)

## Captions / 配图说明

- **Morning Rain** — a player borrows an umbrella, asks about breakfast and comes back to the choice. A swapped umbrella needs fresh confirmation. The example uses dialogue rules and live distances.
- **Rain Shelter** — Sight and sound carry different information. This example uses game-engine physics and rules, without model inference.
- **雨亭** — 视觉和听觉能提供的信息不同。场景直接使用引擎物理与规则，未调用模型推理。
- **Character habits** — three scripted event pairs drive a trained int8 classifier. Choosing a different habit changes the gesture. The game can refuse or interrupt it. The displayed score is a decision value.
- **渡口晨雨** — 借伞时岔开话题，问完早餐再回到选择。两把伞交换位置后，旧选择必须重新确认。这个例子使用预写台词与现场距离。
- **角色习惯** — 三组预设事件交给实际训练的 int8 分类器打分，同一个提示可以配三种反应。角色是否做动作、如何中断，仍由游戏决定。分数是决策值。

The covers use AI-assisted illustration. The gameplay images are unedited Godot 4.8 captures. The 110-turn charts analyze the **0.6.0** dialogue experiment. They do not measure animation quality or physical robot performance. See [credits](../../AUTHORS.md), [license](../../LICENSE) and [notice](../../NOTICE).

封面含 AI 辅助创作的插画，实机图来自 Godot 4.8。110 句实验图表复用 **0.6.0** 对话记录，不能用于评价动作质量或现实机器人性能。作者为 LSM。
