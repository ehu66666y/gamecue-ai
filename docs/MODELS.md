# 第一批本地模型怎么选

**随游戏发布的默认组合是 Qwen2.5-0.5B-Instruct Q4_K_M 和 BGE-small-zh-v1.5 Q8_0。** 两者已在 Godot 4.8 的 Windows x64 导出游戏中使用 CPU 实测。低配手机优先试 BGE 和审核台词，算力和内存极紧时仅带台词。手机性能仍待真机测量。

下表于 2026-12-13 核对模型卡与文件页。除默认组合外，其余候选未在此项目实测。十进制文件体积不能代替内存峰值。另需预留推理库、上下文、临时张量、游戏资源和系统开销。只有开发者明确调用构建工具的 `--fetch` 时才下载默认素材，游戏本身无需下载。

| 建议角色 | 原始模型与许可入口 | 具体量化文件 | 选择理由与限制 |
| --- | --- | --- | --- |
| 弱手机首选，识别意图 | [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)，MIT | [CompendiumLabs Q8_0 · 26.5 MB](https://huggingface.co/CompendiumLabs/bge-small-zh-v1.5-gguf/blob/main/bge-small-zh-v1.5-q8_0.gguf) | 中文向量，适合问路、商店问答、对话分支、图鉴检索。它不会自由写台词。也有 [Xenova INT8 ONNX · 23.9 MB](https://huggingface.co/Xenova/bge-small-zh-v1.5/tree/main/onnx)，走 ONNX 需另接分词和池化 |
| 尽量小的自由生成 | [LiquidAI/LFM2.5-350M](https://huggingface.co/LiquidAI/LFM2.5-350M)，LFM 1.0 | [官方 Q4_K_M · 229 MB](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/blob/main/LFM2.5-350M-Q4_K_M.gguf) | 支持中文，优先试环境短句、简短改写和少量选项。不要交给它长剧情或复杂规则。商用前注意[原许可第 5 条与收入门槛](https://huggingface.co/LiquidAI/LFM2.5-350M/blob/main/LICENSE) |
| 本版默认生成模型 | [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct)，Apache-2.0 | [官方 Q4_K_M · 491 MB](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/main/qwen2.5-0.5b-instruct-q4_k_m.gguf) | 官方量化文件已在渡口样例跑通中文和英文短问答，剧情事实仍要由游戏把关 |
| 中文 NPC 升级候选 | [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B)，Apache-2.0 | [Unsloth Q4_K_M · 533 MB](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/blob/main/Qwen3.5-0.8B-Q4_K_M.gguf) | 先试角色口吻、短问答和线索提示。仅加载文本模型，保持非思考模式。[模型卡](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/main/README.md)提醒这个规格在思考模式下更容易循环 |
| 电脑预生成对照组 | [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)，Apache-2.0 | [官方 Q4_K_M · 1.12 GB](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/qwen2.5-1.5b-instruct-q4_k_m.gguf) | 用于生成台词草稿和日志摘要。用真实内容比较返工量，再决定是否保留更大模型 |

同是 Q4 或 Q8，转换器、词表和保留精度都可能影响体积。第三方量化文件来自表内标出的维护者。程序本身的 LSM 权利声明不覆盖这些模型。商用或随游戏打包前，需要分别核对实际采用的权重、转换物、分词器和推理运行时的分发条件。

## 多语言怎么选

示例里中文与英文的问价都能命中，但英文测试使用了与候选相同的句子。不能据此推断中文 BGE 对英文自由问法或其他语种同样可靠。做跨语言游戏时，先为每种语言分别编写标签、几组同义问法和容易误判的反例，然后按语言记录命中与拒答。

有额外空间时，可把 [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) 作为多语言向量候选。按模型卡为对称语义匹配的两侧都添加 `query: ` 前缀，使用正确的池化与归一化。当前 BGE 适配器采用 CLS 池化，E5 需要单独适配和重新标定，尚未随游戏交付。

## 设备上的实际分工

| 预算 | 运行方式 | 典型内容 |
| --- | --- | --- |
| 游戏已占满设备预算 | 编辑期在开发机生成草稿，审核后只带 JSON | 固定剧情、路人对话、事件反应、任务日志 |
| 能容纳小型向量模型 | 识别意图，游戏按 ID 选择已审核内容 | “什么时候开船”与“几点能过河”都进入船期分支 |
| 具备额外内存和持续算力 | 进程内推理，单请求、短上下文、限定输出 | 次要角色闲聊、轻提示、伙伴反馈 |
| 桌面开发机 | 独立本地运行时，允许更长预算 | 批量预生成、比较模型、回归测试 |

不要按手机标称内存自动开关实时推理。先在游戏最重的场景测可用余量，再测前后台切换与持续运行。端侧 GPU 和驱动兼容性也可能决定后端选择，可参考 [llama.cpp 的 Android 实例](https://github.com/ggml-org/llama.cpp/issues/30920)。

## 试跑与验收

使用与目标游戏一致的模型变体和聊天模板。先看 [运行命令](INTEGRATION.md)，再用同一内容包跑两组模型。`bench` 把第一个请求单列为 warmup，之后按顺序跑指定轮数。成功样本用最近秩法统计 P50、P95，模型失败或回退时另外计数。没有成功样本时百分位是 null。首次请求不一定是冷启动，后端可能已经加载模型。

1. 先检查每条事实是否正确、是否说出隐藏线索、口吻是否稳定。`ok` 只表示输出通过结构检查。
2. 向量任务至少给每类准备多种口语问法和一组无关提问。分别记录误选、澄清和漏选，调整相似度及分差阈值。
3. 真机比较关模型、仅匹配、实时生成三种模式下的帧时间、峰值进程内存、首答时间、持续运行温度和耗电。连续切换场景和取消对话，确认不会显示上一场景的回答。
4. 在代表性真机上达不到帧预算，或错误率影响游戏进度，就使用匹配或预写路径。存档、伤害、经济结算和任务完成条件始终由游戏代码判定。

## 文件校验

默认的 Qwen2.5 0.5B 和 BGE 已下载并核验 SHA-256，其余来自对应文件页。若维护者更新模型，先核对版本和变更，再更新摘要。

```text
5a88d266870fbd27c6f329df60de80e2d4cf3bbd5e6f080bd5c1b2e5abb12039  bge-small-zh-v1.5-q8_0.gguf
7e6f72643caafc9a68256686638c4d7916f2cec76d1df478d4c3ddcd95a6aed4  LFM2.5-350M-Q4_K_M.gguf
74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db  qwen2.5-0.5b-instruct-q4_k_m.gguf
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517  Qwen3.5-0.8B-Q4_K_M.gguf
6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e  qwen2.5-1.5b-instruct-q4_k_m.gguf
```

Windows 可用 `Get-FileHash -Algorithm SHA256 -LiteralPath '模型文件路径'`。
