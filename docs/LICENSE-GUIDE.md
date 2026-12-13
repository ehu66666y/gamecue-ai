# GameCue AI 授权与发行指南

**当前许可为 Apache-2.0。** LSM 自 0.2.1 起将 GameCue AI 的原创代码、示例与文档按 [Apache License 2.0](../LICENSE) 授权。允许修改、再分发、商用和闭源游戏集成。版权及署名见 [NOTICE](../NOTICE)，开发过程见[作者与 AI 辅助说明](../AUTHORS.md)。旧归档保持原样。第三方组件、模型及其他权利人提供的内容适用各自的条款。

**Current license.** Starting with v0.2.1, LSM licenses the original code, examples and documentation under [Apache-2.0](../LICENSE). Commercial and closed-source integration is allowed. When redistributing, provide the license, mark modified files, retain applicable notices in source and preserve relevant attribution from [NOTICE](../NOTICE). Check third-party licenses separately. The alternatives below are for comparison only.

核对日期为 2026-12-13。以下按软件和模型发行中的常见场景说明。涉及组合边界、商店条款或合同中的特别约定时，要对照实际文件、链接方式和合同文本判断。

## 一、谁需要什么权利

| 对象 | 实际行为 | 需要处理的权利 |
| --- | --- | --- |
| LSM 自己制作游戏 | 把接口移植到多款自有游戏并出售 | 对自己有权控制的原创部分可自行决定。另行核对第三方库、引擎、运行时、权重、字体和素材 |
| 普通玩家 | 下载、安装、运行成品、备份、更新 | 发行商可为自己的游戏设置玩家条款。GameCue AI 及第三方组件已授予的权利分别保留 |
| 其他开发者 | 复制插件、改源码、编译、随商业游戏发给玩家 | Apache-2.0 允许这些行为。分发时按第 4 条保留许可、适用声明和变更标记 |
| 工作室或外包商 | 共享私有源码、交付定制版、把组件交给客户 | 在合同中区分项目私有资产与开源组件，并将许可和署名材料交给客户 |
| 贡献者 | 提交代码、测试、示例、美术或翻译 | 记录权利来源与许可范围。若以后要双重授权，需要足够的再授权权利，不能自动假定贡献的版权归 LSM |

**仓库可见性与代码许可独立。** GitHub 公开仓库允许用户按平台条款查看和 fork。GameCue AI 的使用、修改和分发权来自本项目的 Apache-2.0 许可。选择许可不会自动创建或公开远端仓库。见 [GitHub 仓库授权说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) 和 [无公共许可的效果](https://choosealicense.com/no-permission/)。

## 二、常用许可横向比较

表格假设外部团队想把受保护的软件用于收费、闭源游戏，且没有额外取得商业许可。“开源范围”指触发相应义务后需要向哪些人提供哪些源码。各项许可均有具体条件。

| 许可或模式 | 别人能否收费使用 | 能否保持其游戏闭源 | 分发时最重要的义务 |
| --- | --- | --- | --- |
| 保留全部权利且无公共许可 | 未获公共授权 | 取决于另行签署的许可 | 事先取得必要授权。免费项目也不能仅凭免费就复制分发 |
| **定制商业许可** | 按合同 | 可以约定 | 约定计费、项目范围、平台、更新、转授权和可再分发文件 |
| **仅非商业 / 源码可见** | 条款一般会限制收费或商业场景 | 由条款决定 | 必须定义广告、打赏、发行商合作、内部商业使用等边界。限制用途的协议不符合 [OSI 开源定义](https://opensource.org/osd) |
| [MIT](https://opensource.org/license/mit) | 可以 | 通常可以 | 在软件副本或实质性部分保留版权与许可声明，实务中随包附完整文本 |
| [BSD-2-Clause](https://opensource.org/license/bsd-2-clause) | 可以 | 通常可以 | 源码保留声明、条件和免责内容。二进制在文档或随附材料中再现这些内容 |
| [BSD-3-Clause](https://opensource.org/license/bsd-3-clause) | 可以 | 通常可以 | 在 BSD 两条款基础上，未经书面许可不得用权利人或贡献者名义为产品背书 |
| **[Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0)（当前）** | 可以 | 通常可以 | 附许可证、标明修改，保留适用声明，处理上游 NOTICE，含明确的有限专利授权 |
| [MPL-2.0](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) | 可以 | 独立游戏文件通常可以 | 分发时让收件人取得受 MPL 覆盖的文件源码及其修改。新建文件若包含覆盖代码，也可能被覆盖 |
| [LGPL-3.0](https://opensource.org/license/lgpl-3-0) | 可以 | 满足组合和重新链接条件时可以 | 交付库的相应源码、声明和修改，允许用户替换库或重新组合，并保留调试库修改所需的权利 |
| [GPL-3.0](https://opensource.org/license/gpl-3-0) | 可以 | 若属于受覆盖的整体作品，通常不能 | 传递组合程序时按 GPL 授权受覆盖整体，并以合规方式向接收者提供对应源码等材料 |
| [AGPL-3.0](https://opensource.org/license/agpl-3-0) | 可以 | 组合边界与 GPL 类似 | 除分发条件外，修改后的程序支持网络交互时，还要向远程交互用户显著提供对应源码获取机会 |
| [EUPL-1.2](https://opensource.org/license/EUPL-1.2) | 可以 | 取决于是否构成受覆盖的衍生作品 | 对分发和传播约定源码及传递许可，涵盖提供核心功能访问的情形，另有列举的兼容许可机制 |
| [Unlicense](https://choosealicense.com/licenses/unlicense/) / [CC0](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en) | 通常可以 | 通常可以 | 在法律允许范围内尽量放弃版权控制。CC0 含后备许可且不让渡商标或专利，不能处理自己并不拥有的权利 |

## 三、容易混淆的差别

### 1. 商业使用、收费、闭源和独占

MIT、Apache、GPL 都允许商业使用。GPL 软件可以收费出售，接收者也可以在符合条件时继续复制、修改和分发。打算禁止其他团队把 SDK 做成竞争产品、限制使用行业或收取强制授权费，需要保留控制权并另写许可。把“免费开源”和“可在闭源游戏中任意使用”混在一起会直接影响发行。见 [OSI 开源定义](https://opensource.org/osd) 和 [GNU GPL FAQ](https://www.gnu.org/licenses/gpl-faq.html)。

### 2. MIT、BSD 和 Apache 到底差在哪里

- **MIT** 适合小型通用库。对方可以改名、修改后闭源出售，也可以把它嵌入另一个 SDK。原许可和版权声明仍须按条件保留。条文没有像 Apache 那样逐项列出专利授权与终止机制。
- **BSD-2** 明列源码与二进制分发时放声明的位置。**BSD-3** 再处理作者名义用于宣传的风险。保留版权行与宣称 LSM 推荐某款产品是两件事。
- **Apache-2.0** 的专利许可限于贡献者可许可、且被相关贡献单独或按许可所述组合必然涉及的专利权利要求。若对该作品或对应贡献发起条款所述的专利诉讼，相关专利许可会终止。分发要附许可，修改的文件要醒目标明变动，源码中的适用声明应保留。上游带 NOTICE 时，衍生作品应按第 4 条保留适用归属信息。没有上游 NOTICE 时无需凭空编造。商标使用权不随代码许可一并授予，见 [Apache 第 3、4、6 条](https://www.apache.org/licenses/LICENSE-2.0)。
- 上述许可一般不强制在游戏主菜单展示作者姓名。把版权与许可放进可随包取得的 `Licenses/`，并在制作人员或设置里提供入口，便于玩家找到。若其他组件另有要求，逐项满足。

### 3. MPL、LGPL 和 GPL 的源码范围

**MPL 按文件划分。** 假如修改 `GameAIClient.cs` 并发行编译结果，若该文件适用 MPL，通常应提供该文件及其他受覆盖文件的对应源码，并告知取得方式。游戏角色、美术、独立脚本未因同处一个工程自动适用 MPL。把覆盖代码复制进自己的文件可能扩大范围。见 [Mozilla FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)。

**LGPL 重点在库和可替换性。** 仅保留一个 DLL 文件名并不能自动合规。动态方式要允许兼容修改版按条件工作。静态链接或把托管代码合并编译时，可能需要提供应用目标文件、重新链接材料和相应说明。限制逆向工程的玩家协议必须为调试库修改留下条款要求的空间，某些设备还涉及安装信息。Unity IL2CPP、移动端签名和商店分发尤其需要先验证。见 [LGPL 第 4 条](https://opensource.org/license/lgpl-3-0) 和 [Qt 的实际合规说明](https://www.qt.io/licensing/open-source-lgpl-obligations)。

**GPL 关注组成的作品。** 真正独立的程序放进同一个压缩包可能属于聚合。若库和游戏形成受覆盖的单一作品，则发行时可能需要按 GPL 提供该整体的对应源码及相关构建材料。文件扩展名、静态或动态链接、是否通过 HTTP 都不能独自决定边界。内部修改且不向外传递，通常不会仅因此产生面向公众发布代码的义务。对接收者履行源码义务也不等于必须在 GitHub 公开整个公司仓库。见 [GPL 第 5、6 条](https://opensource.org/license/gpl-3-0) 和 [GNU 关于聚合与组合的说明](https://www.gnu.org/licenses/gpl-faq.html#MereAggregation)。

### 4. AGPL、EUPL 对服务器的影响

[AGPL 第 13 条](https://opensource.org/license/agpl-3-0)特别覆盖修改后的程序与远程用户的网络交互。若把修改版作为在线 NPC 服务运行，须按条款通过标准方式免费提供对应源码。普通远程客户端是否构成衍生作品需另判，不能一概认为游戏客户端的美术和代码全部受影响。

[EUPL-1.2](https://opensource.org/license/EUPL-1.2) 对分发和传播的定义包括向他人提供核心功能的访问。兼容条款有明确的适用情形和清单。研究过的 [NobodyWho](https://github.com/nobodywho-ooo/nobodywho) 采用该许可，若未来直接纳入其代码或库，需要单独判断。当前玩家包使用本项目编写的绑定和 llama.cpp。

### 5. 双重许可与以后改主意

一种做法是向符合公开条件的用户提供一套许可，同时向需要不同义务的商业客户另签合同。若已经按 MIT 或 Apache 发布同一版本，很多闭源商业场景已经获得充分权限，不能指望对同样的使用再强制收费。可收费的对象仍可包括维护、定制、支持和额外权利。

改变未来版本的许可前，先确认所有权利人、贡献授权、引用的第三方文件和既有合同。删除仓库或改掉 LICENSE 并不会自动收回已按 Apache-2.0 授予的权利。使用本次授权时建议从 0.2.1 或后续适用同一许可的版本获取代码，并保留相应版本的许可记录。

## 四、这次随游戏交付的组件

以下清单针对默认 Windows x64 完整版。轻量版去掉 Qwen，纯台词版还去掉 BGE 和原生推理依赖。版本、文件名与摘要见[构建输入](../native/sources.json)。替换模型后必须按新文件重新核对。

| 组件 | 来源与条款 | 打包时的处理 |
| --- | --- | --- |
| GameCue AI 原创代码、示例、文档 | [Apache-2.0](../LICENSE)、[署名](../NOTICE)和[AI 辅助声明](../AUTHORS.md) | `Licenses/` 内含 `LICENSE`、`NOTICE` 与 `AUTHORS.md`。项目声明不覆盖下列第三方内容 |
| Godot 4.8 | [Godot MIT](https://godotengine.org/license/) 及[引擎第三方许可说明](https://docs.godotengine.org/en/stable/about/complying_with_licenses.html) | 附 `Godot-LICENSE.txt` 和 `Godot-COPYRIGHT.txt`。Godot 允许制作闭源游戏，仍须履行引擎及所用组件的声明要求 |
| llama.cpp b13171、ggml | [llama.cpp MIT](https://github.com/ggml-org/llama.cpp/blob/b13171/LICENSE)、[ggml MIT](https://github.com/ggml-org/ggml/blob/master/LICENSE) | 随运行库附两份原文。它们的许可不授予模型权重的权利 |
| LLVM OpenMP | [LLVM 许可及例外](https://llvm.org/LICENSE.txt) | 按实际 CPU 发布包附带的 `LICENSE-LLVM-OpenMP` 保存为 `OpenMP.txt`，包含 LLVM 例外 |
| Microsoft Visual C++ Redistributable | [Microsoft 分发说明](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170) | 从开发工具的 VC143 Redist 取应用本地 DLL。正式公开分发前确认构建者的 Visual Studio 许可和允许再分发清单，不从系统目录随意复制组件 |
| Qwen2.5-0.5B-Instruct Q4_K_M | [官方 GGUF 及 Apache-2.0](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/main/LICENSE) | 保留原文件字节与许可，附 `Qwen.txt` 和摘要。更换为其他大小或模型家族要重新核对许可 |
| bge-small-zh-v1.5 Q8_0 | [BAAI 原始模型](https://huggingface.co/BAAI/bge-small-zh-v1.5) 和 [CompendiumLabs 转换物](https://huggingface.co/CompendiumLabs/bge-small-zh-v1.5-gguf) 均标注 MIT | 记录两方来源、原项目许可 `BGE.txt` 及实际摘要。该量化文件来自第三方，正式发行前留存具体修订与署名材料 |

两种权重均为外部已发布模型。把文件塞进 PCK、改名、压缩或只在本机解包，都不消除随游戏向玩家分发权重时的义务。采用另一种量化、微调、合并权重或单独分词器时，依次检查原模型、转换版本、词表、适配器、媒体素材和推理代码。不要把一个仓库的 LICENSE 套用到整条供应链。

**候选模型的例外。** [LFM2.5-350M 的 LFM 1.0 原文](https://huggingface.co/LiquidAI/LFM2.5-350M/blob/main/LICENSE)定义了年收入 1,000 万美元或以上的门槛，第 5 条对超过门槛的商业使用有限制。达到边界时应先核对法律实体范围和许可方解释，再决定是否另签协议。该模型不在当前玩家包内。

AI 辅助开发说明用于披露创作过程。它不自动授予第三方素材、角色、声音、训练数据或生成内容的商业权利。示例里的角色与文本应和游戏实际素材一起进入发布前审查。玩家协议中的使用限制也应为第三方许可已授予的权利留出空间。

## 五、把 GameCue AI 随游戏发行

1. **附许可。** 给接收者提供完整 [LICENSE](../LICENSE)。Godot 和 Unity 包内为 `LICENSE.md`。Windows 示例把原文放在 `Licenses/LICENSE`。
2. **保留署名和适用声明。** 分发衍生作品时保留 [NOTICE](../NOTICE) 中适用的署名信息。可以随包提供可读文本，也可以使用第 4 条规定的文档或通常展示第三方声明的界面。分发衍生作品源码时保留与该作品有关的版权、专利、商标和署名声明。
3. **标出改动。** 若对 GameCue AI 的文件做修改并分发，在修改过的文件中显著说明已修改。可以在相应源码文件头记录修改方与修改内容。Apache-2.0 本身不要求公开游戏或 SDK 修改版源码。
4. **区分其他组件。** 对照上表逐项核验实际装入游戏的引擎、DLL、模型和素材。游戏自有内容可以有单独许可。项目名称和标识的商标使用不因代码许可自动放开。
5. **检查最终安装包。** 确认玩家解压后能看到许可和署名。模型版保留 `Licenses/THIRD-PARTY.md` 及相关许可。自定义模型通过 `--licenses` 加入相应文件。

具体条件见 [Apache-2.0 第 2 至 6 条](https://www.apache.org/licenses/LICENSE-2.0)。
