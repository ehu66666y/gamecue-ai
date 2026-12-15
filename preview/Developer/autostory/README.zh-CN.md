# 换用本地剧情模型

[English](README.md) · [剧情工作进程](../DevKit/stage/README.zh-CN.md) · [本地服务](../DevKit/local_story/README.zh-CN.md)

把一份来源可信的 GGUF 放进单独的模型目录。开发工具、原版 Windows x64 播放包里的 `GameCueStory` 和输出目录都放在模型目录之外。使用 Python 3.11 以上版本并启用隔离导入。导入器只读取模型数据，不安装组件、不训练、不连接服务，也不运行模型目录里的程序。

| 判断 | 含义 |
| --- | --- |
| `reuse` | 模型的 SHA-256 与原版完全相同，改过文件名也会沿用原版工作进程和清单。 |
| `adapt` | 文件符合已检查的 Qwen2 对话格式。Windows 工具包需包含校验通过的 `StoryAdapter.exe`，导入器会生成新目录并实测。 |
| `adapter_required` | 换用兼容的本地服务，或为该模型单独编写适配器。分词器、对话格式或架构不匹配时需另行验证。编码器无法生成剧情建议。 |

当前适配器接受单文件、小端、最大 4 GiB 的 GGUF v3。要求使用与随包 Qwen2.5 Instruct 相同的对话模板和完整分词器，至少支持 2,048 个上下文词元，并符合受支持的稠密张量布局。分片、LoRA 增量权重和其他对话模型家族不在此范围。判断依据是文件内容。请核对模型来源，独立进程不具备安全沙箱的隔离能力。

## Python 接口

从已核验的工具包加载 `autostory.py` 为 `story`。`output` 应指向尚未创建的目录，父目录须已存在。

```python
plan = story.inspect_story(model)
if plan["action"] in ("reuse", "adapt"):
    build = story.prepare_story(model, runtime, output, expected_sha256=plan["modelSha256"])
    story.verify_story(output, expected_manifest_sha256=build["manifestSha256"])
```

通过 Windows 完整开发包提供的 `autostory/StoryAdapter.exe` 运行。原始运行库提供校验清单、固定的 CPU 库和许可文件。模型数据全部取自选中的 GGUF。轻量源码包提供适配器源码，不包含该程序。

导入器要求真实 CPU 进程在 15 秒内就绪，两条合成剧情请求各在 3.5 秒内返回有效选项，并应答取消指令。任何一步失败都会丢弃临时目录。两次都选择静止也可能符合协议，发布前请用自己的场景判断动作是否合适。

## 部署

复制整个新目录，继续调用 Godot 的 `worker.start(directory, worker_sha256)` 或 Unity 的 `Worker.Start(directory, workerSha256)`。适配器会校验固定的 DLL，并用 81 字节的 `StoryModel.sha256` 核对 `assets/story.gguf` 的长度和 SHA-256。请在目录之外可信的构建记录里保留 `manifestSha256`，核验安装目录时用它作依据。只固定程序哈希无法发现模型和校验记录同时被替换。分发前还需核对替换模型的许可及声明要求。

## 源码验证

先在完整开发包运行 `python -I -B -S adapt.py --plan` 检查输入，再按 [适配指南](../ADAPT.zh-CN.md) 实测。测试报告里的变体仅修改名称元数据，没有更换模型张量。
