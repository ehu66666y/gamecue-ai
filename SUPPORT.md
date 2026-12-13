# GameCue AI · Help / 使用帮助

[Report a bug / 报告故障](https://github.com/ehu66666y/gamecue-ai/issues/new?template=01-bug.yml) · [Ask for help / 接入求助](https://github.com/ehu66666y/gamecue-ai/issues/new?template=02-integration.yml) · [Suggest a feature / 功能建议](https://github.com/ehu66666y/gamecue-ai/issues/new?template=03-feature.yml)

**Security issue?** [Report it privately to LSM](https://github.com/ehu66666y/gamecue-ai/security/advisories/new). **发现安全问题？** 请用[私密入口](https://github.com/ehu66666y/gamecue-ai/security/advisories/new)，勿在公开 Issue 披露漏洞细节。

## English

| What you see | What to check first |
| --- | --- |
| The download has no `GameCueAI.exe`. | [Releases](https://github.com/ehu66666y/gamecue-ai/releases/latest) lists three ready-to-play ZIPs starting with `GameCueAI-Windows-`. The source archives and engine kits are for developers. |
| The game won’t start. | Extract the whole ZIP on Windows x64. Keep the DLLs next to the executable. Check the [release checksums](https://github.com/ehu66666y/gamecue-ai/releases/latest) if extraction fails. |
| Cen repeats a scripted line. | The scripted build and source demo do this by design. In the full and light builds, try again after the first load. Ask “How much is the fare?” and note the label above the reply. For the Chinese matching model, try “我想赶最早的船” in Chinese mode. |
| The first launch uses extra disk space. | The full build caches about 518 MB of embedded weights locally. It checks and reuses them on later launches. No model download is needed. |
| My Godot export only uses scripted replies. | Check `GameCueAI.bundle_status`. During `warming`, dialogue still works. For `failed`, inspect `files`. For `offline`, check that the manifest and native runtime made it into the build. Follow the [export guide](docs/BUNDLING.md). |
| I’m using Unity, C# or a phone. | The [managed SDK](packages/com.lsm.gameai/README.md) supports scripted replies and custom providers. The included native runtime targets Godot on Windows x64. Mobile devices need a compatible backend and on-device tests. |

Still stuck? [Search existing issues](https://github.com/ehu66666y/gamecue-ai/issues) or [open a new one](https://github.com/ehu66666y/gamecue-ai/issues/new/choose) in English or Chinese. Include the version, platform, one fictional example and the result. Remove credentials, full logs, player data and unreleased content.

## 简体中文

| 遇到的问题 | 先检查这里 |
| --- | --- |
| 下载后找不到 `GameCueAI.exe` | 在[发行页](https://github.com/ehu66666y/gamecue-ai/releases/latest)选文件名以 `GameCueAI-Windows-` 开头的三个 ZIP 之一。源码包和引擎插件供开发者接入。 |
| 游戏无法启动 | 在 Windows x64 上完整解压，保留可执行文件旁的 DLL。若解压报错，可用[发行页](https://github.com/ehu66666y/gamecue-ai/releases/latest)的 `SHA256SUMS.txt` 核对文件。 |
| 阿岑总是重复同一句台词 | 纯台词版和源码示例默认使用预写回答。完整版和轻量版可等首次加载结束后再问「我想赶最早的船」，观察回答上方标注的来源。附带的语义匹配模型主要针对中文。 |
| 第一次启动额外占用了磁盘 | 完整版在本地缓存约 518 MB 的内嵌权重，后续启动会校验并复用，无需联网下载模型。 |
| 自己导出的 Godot 游戏只用预写台词 | 查看 `GameCueAI.bundle_status`。`warming` 表示模型还在加载，`failed` 时检查 `files`，`offline` 时检查导出包里是否包含清单和原生运行库。详见[导出指南](docs/BUNDLING.md)。 |
| 想接入 Unity、C# 或手机 | [托管 SDK](packages/com.lsm.gameai/README.md)支持预写台词和自定义推理后端。当前附带的原生运行库面向 Windows x64 上的 Godot，手机还需要适配后端并在真机验证。 |

还没解决？可以[搜索已有问题](https://github.com/ehu66666y/gamecue-ai/issues)，也可以[新建反馈](https://github.com/ehu66666y/gamecue-ai/issues/new/choose)。中英文均可。请写明版本、平台、一个虚构的复现例子和实际结果。请勿上传凭据、完整日志、玩家数据或未发布的游戏内容。
