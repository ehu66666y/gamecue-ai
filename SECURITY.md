# Security / 安全问题

**[Report a vulnerability privately to LSM · 私下向 LSM 报告漏洞](https://github.com/ehu66666y/gamecue-ai/security/advisories/new)**

Include the affected version, platform, impact and a minimal example using fictional data. Keep security details out of public issues. Omit credentials, full logs, player chat and private game assets. For ordinary setup or gameplay problems, see [Support](SUPPORT.md).

请注明受影响的版本、平台、影响范围，并用虚构数据说明如何复现。漏洞细节请走上方私密入口。请勿附上密钥、完整日志、玩家对话或未公开的游戏素材。普通的安装和运行问题请看[使用帮助](SUPPORT.md)。

## Local inference

The Windows player runs inference in the game process. Treat the runtime, model files, DLLs and manifest as trusted build inputs. Check the publisher, license and hashes before bundling. A cache hash cannot authenticate the installer. Review any third-party adapter’s network and logging behavior separately.

The optional development bridge listens on loopback only when started explicitly. Use `GAMEAI_TOKEN` on shared machines. Send only the context needed for the current cue. Treat model output as untrusted text, disable rich text and check every proposed action against game state.

## 本地推理的信任边界

玩家包使用进程内推理，启动无需访问网络。运行时、模型、相邻 DLL 和清单均视为游戏安装内容，不能由玩家输入、存档或远程回复指定。在可信环境构建，核对 `native/sources.json` 和生成物摘要，发布时保护安装包来源。内嵌缓存的 SHA-256 不能替代代码签名。仅用 `scripts/prepare_vendor.py --fetch` 主动获取开发素材。自定义适配器的数据流由集成方另行核查。

- 默认使用预写内容，无需模型、网络权限或后台服务。只有显式启动 HTTP 桥接才会监听本机端口。目标地址由进程启动参数配置，游戏事件不能提供 URL。
- 原生 HTTP 客户端只连接 127.0.0.1，禁用代理、重定向与 Cookie。聊天和向量后端响应上限分别为 64 KiB 和 512 KiB。第三方引擎的下载、遥测、日志与外部转发由该引擎管理，接入前单独检查。
- 同机的其他程序可以占用端口或向未启用令牌的服务发请求。共享设备上使用 GAMEAI_TOKEN，并由可信的启动器管理服务进程。不向浏览器或局域网开放端口。
- 只把最少的必要上下文发给模型。不要发送身份凭据、未公开剧情、完整存档或隐私数据。CLI 的 play、bake 会在终端显示台词，测试和公开问题请使用虚构示例。
- 将推理结果当作不可信输入。渲染时关闭富文本，拒绝脚本执行和动态路径，关键操作必须在权威游戏状态上再次授权。匹配得分不构成权限。
- 模型与运行时由部署者选择。核对发布者、文件版本、摘要和许可证，避免在游戏中加载来源不明的插件或执行模型仓库中的脚本。
