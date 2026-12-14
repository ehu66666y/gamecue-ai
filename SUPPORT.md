# GameCue AI · Help / 使用帮助

[Discussions / 交流与提问](https://github.com/ehu66666y/gamecue-ai/discussions) · [Unexpected character action / 角色误动作](https://github.com/ehu66666y/gamecue-ai/issues/new?template=04-behavior.yml) · [Bug / 故障](https://github.com/ehu66666y/gamecue-ai/issues/new?template=01-bug.yml) · [Integration / 接入求助](https://github.com/ehu66666y/gamecue-ai/issues/new?template=02-integration.yml) · [Feature / 功能建议](https://github.com/ehu66666y/gamecue-ai/issues/new?template=03-feature.yml)

**Security issue?** [Report it privately to LSM](https://github.com/ehu66666y/gamecue-ai/security/advisories/new). **发现安全问题？** 请用[私密入口](https://github.com/ehu66666y/gamecue-ai/security/advisories/new)，勿在公开 Issue 披露漏洞细节。

## English

**To play on Windows x64, choose Full or Review from v0.6.0.** Extract the whole ZIP and run `GameCueAI.exe`.
For a browser example or the Godot plugin, use v0.6.1.

| What you want | Download |
| --- | --- |
| Play Rain House, North Bay Ferry and Rain Market with bilingual matching | [Windows Full · v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Full-0.6.0.zip) |
| Try indirect requests such as “Pass whichever is easiest to reach” | [Windows Review · v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Review-0.6.0.zip) uses Qwen2.5 for an extra classification step and omits the fitted ferry pair. |
| Edit the Windows project with the Full model profile | [Fitted Kit · v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Fitted-Kit-0.6.0.zip). Import `project.godot` in Godot 4.8. |
| Add the plugin to an existing Godot project | [Godot Store · v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-Store-0.6.1.zip). Copy `addons/` into the project, enable GameCue AI and run `addons/gamecue_ai/examples/first_scene/first_scene.tscn` with F6. |
| Explore a sample in the browser | [Playground · v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip) · [Browser guide](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/docs/PLAYGROUND.md) |

| What you see | What to check first |
| --- | --- |
| The game won’t start. | Keep the DLLs beside the executable. Compare your ZIP against the checksums for its version, [v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/SHA256SUMS.txt) or [v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/SHA256SUMS.txt). |
| Cen repeats a line. | Full selects authored dialogue. Wait for the encoders to load, ask “How much is the fare?” and note the source shown above the reply. The Store example also works without any model. |
| The first launch uses extra disk space. | Full and Fitted Kit cache about 54 MB of encoders locally. Review uses a different model set and can prefill its classifier prompt while idle. |
| My Godot export only uses scripted replies. | Check `GameCueAI.bundle_status`. During `warming`, dialogue still works. For `failed`, inspect `files`. For `offline`, check that the manifest and native runtime made it into the build. Follow the [export guide](docs/BUNDLING.md). |
| I’m using Unity, C# or a phone. | The [managed SDK](packages/com.lsm.gameai/README.md) supports scripted replies and custom providers. The included native runtime targets Godot on Windows x64. Mobile devices need a compatible backend and on-device tests. |

Still stuck? [Search existing issues](https://github.com/ehu66666y/gamecue-ai/issues) or [open a new one](https://github.com/ehu66666y/gamecue-ai/issues/new/choose) in English or Chinese. Include the version, platform, one fictional example and the result. Remove credentials, full logs, player data and unreleased content.

## 简体中文

**在 Windows x64 上试玩，请下载 v0.6.0 玩家版或复核版。** 完整解压后运行 `GameCueAI.exe`。浏览器示例与 Godot 商店插件使用 v0.6.1。

| 想做什么 | 下载与使用 |
| --- | --- |
| 试玩雨夜小屋、北湾渡口和北湾雨市，体验中英文匹配 | [Windows 玩家版 · v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Full-0.6.0.zip) |
| 试试“拿把伸手就够得着的”等间接说法 | [Windows 复核版 · v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Review-0.6.0.zip) 使用 Qwen2.5 额外复核分类，不含玩家版的渡口双编码器配置。 |
| 修改场景并保留玩家版模型配置 | [可编辑工程 Fitted Kit · v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Fitted-Kit-0.6.0.zip)，在 Godot 4.8 中导入 `project.godot`。 |
| 给已有 Godot 工程加插件 | [Godot 商店插件 · v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-Store-0.6.1.zip)。将 `addons/` 合并到工程根目录，启用 GameCue AI，打开 `addons/gamecue_ai/examples/first_scene/first_scene.tscn` 后按 F6。 |
| 用浏览器试一段交互 | [Playground · v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip) · [运行说明](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/docs/PLAYGROUND.md) |

| 遇到的问题 | 先检查这里 |
| --- | --- |
| 游戏无法启动 | 保留可执行文件旁的 DLL，用对应版本的校验清单核对 ZIP，可选 [v0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/SHA256SUMS.txt) 或 [v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/SHA256SUMS.txt)。 |
| 阿岑总是重复同一句台词 | 玩家版从预写回答中选择台词。等编码器就绪后，问“过河多少钱？”，观察回答上方标注的来源。商店插件的首个示例无需模型即可运行。 |
| 第一次启动额外占用了磁盘 | 玩家版和 Fitted Kit 在本地缓存约 54 MB 的编码器权重。复核版使用不同的模型，空闲时可能预填充分类提示词。 |
| 自己导出的 Godot 游戏只用预写台词 | 查看 `GameCueAI.bundle_status`。`warming` 表示模型还在加载，`failed` 时检查 `files`，`offline` 时检查导出包里是否包含清单和原生运行库。详见[导出指南](docs/BUNDLING.md)。 |
| 想接入 Unity、C# 或手机 | [托管 SDK](packages/com.lsm.gameai/README.md)支持预写台词和自定义推理后端。当前附带的原生运行库面向 Windows x64 上的 Godot，手机还需要适配后端并在真机验证。 |

还没解决？可以[搜索已有问题](https://github.com/ehu66666y/gamecue-ai/issues)，也可以[新建反馈](https://github.com/ehu66666y/gamecue-ai/issues/new/choose)。中英文均可。请写明版本、平台、一个虚构的复现例子和实际结果。请勿上传凭据、完整日志、玩家数据或未发布的游戏内容。
