# Credits and AI use · 作者与 AI 使用说明

**[LSM](https://github.com/ehu66666y)** created GameCue AI. **Ehu Dynamics** is the Godot publisher.

## How AI helped during development

- **Testing.** AI helped turn manual checks into a [repeatable Godot replay](https://github.com/ehu66666y/gamecue-ai/blob/v0.7.0/tests/store_addon.py). The script installs the add-on in a blank project and simulates clicks in English and Chinese. It checks that a breakfast question preserves the umbrella request, swapping the umbrellas invalidates the old choice and confirming twice transfers only one item. The script reads the scene state and inventory to determine the result.
- **Illustration and screenshots.** Generative AI helped create the ferry illustration on the promotional covers. AI also assisted with the [GDScript drawing code](https://github.com/ehu66666y/gamecue-ai/blob/v0.7.0/godot/addons/gamecue_ai/examples/first_scene/ferry_art.gd) for the rain, umbrellas and pier. The Godot Store thumbnail and gallery are captures of the running scene.
- **Code and writing.** AI helped draft and revise parts of the GDScript implementation, including [request handling and handoff checks](https://github.com/ehu66666y/gamecue-ai/blob/v0.7.0/godot/addons/gamecue_ai/examples/first_scene/first_scene.gd#L145-L192), sample dialogue and technical documentation.

AI also helped with C# integration, the analysis scripts and the bilingual benchmark charts. The held-out sentences are synthetic. The reported timings and state changes come from recorded runs. No player survey is implied.

For the 0.8 studies, separate AI sessions drafted unfamiliar worlds, wrote synthetic requests and checked their labels. The T study used an additional author for visible attributes. The programs recorded decisions before scoring. Separate authors can share blind spots, so these studies cannot predict the distribution of requests in your application. Developers can review the [protocol](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/benchmarks/launch08/PROTOCOL.md) or [recount the captures](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/EDGE-PACK.md).

**At runtime**, the included *Morning Rain* scene uses editable dialogue choices and checks object positions in the game. It works offline without model weights, an API key or the AI tools used during development. Developers can connect a local model separately.

## AI 使用说明

GameCue AI 由 **[LSM](https://github.com/ehu66666y)** 创作，Godot 发布者为 **Ehu Dynamics**。

- **测试流程优化。** AI 协助把手动试玩步骤整理成[可重复运行的回归测试](https://github.com/ehu66666y/gamecue-ai/blob/v0.7.0/tests/store_addon.py)。脚本将插件安装到空白 Godot 工程，分别用中英文模拟点击。它会检查玩家插话问早餐后借伞请求是否仍在、两把伞换位后旧选择是否失效，以及重复确认时是否只交付一把伞。测试直接读取场景状态、伞架和背包内容来判定结果。
- **绘图与截图。** 宣传封面的渡口插画由生成式 AI 辅助创作。AI 也协助编写了绘制雨丝、伞面和码头的 [GDScript 绘图代码](https://github.com/ehu66666y/gamecue-ai/blob/v0.7.0/godot/addons/gamecue_ai/examples/first_scene/ferry_art.gd)。Godot 商店的缩略图和图集均截自实际运行的场景。
- **部分代码与文字。** AI 协助编写和修改了部分 GDScript 功能代码，包括[对话请求处理和物品交付校验](https://github.com/ehu66666y/gamecue-ai/blob/v0.7.0/godot/addons/gamecue_ai/examples/first_scene/first_scene.gd#L145-L192)，也参与了示例对白和技术文档的编写与校对。

AI 也参与了部分 C# 接入、数据分析脚本与双语图表的制作。盲测句子由 AI 编写，耗时和状态变化来自实际运行记录。没有用这些样本代替真人玩家调查。

0.8 的实验用不同的 AI 会话编写陌生场景和模拟请求、复核标注。T 组另有一名 AI 编写者负责描述可见属性。程序先记录判断，再与参考答案对照。分开编写仍可能存在共同盲点，无法推断你的产品里各种请求的实际比例。可查看[实验约定](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/benchmarks/launch08/PROTOCOL.md)或[复算原始记录](https://github.com/ehu66666y/gamecue-ai/blob/v0.8.0/docs/EDGE-PACK.zh-CN.md)。

**运行时**，随包的《渡口晨雨》使用可编辑的预写对白和场景中的物品位置判断。示例可以离线运行，无需模型权重、API 密钥或开发时使用的 AI 工具。开发者可另行接入本地模型。

## License · 许可

Copyright 2026 LSM. GameCue AI is licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for attribution. Third-party components and model weights retain their own licenses.

版权所有 © 2026 LSM。GameCue AI 原创部分采用 [Apache-2.0](LICENSE) 许可，署名信息见 [NOTICE](NOTICE)。第三方组件和模型权重适用各自的许可。
