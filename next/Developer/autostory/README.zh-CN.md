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

`runtime` 是配套 Windows x64 试玩包中的原版 `GameCueStory` 目录，提供清单、工作程序、CPU 库和许可文件。权重全部来自选中的 GGUF。走 `adapt` 分支时，使用完整 Windows 开发包中与 `autostory.py` 同级且通过校验的 `StoryAdapter.exe`，也可用 `adapter_path` 指定该程序的路径。便携源码构建附带[适配器源码](source/worker.cpp)，不含可执行程序及其构建工具。

导入器要求真实 CPU 进程在 15 秒内就绪，两条合成剧情请求各在 3.5 秒内返回有效选项，并应答取消指令。任何一步失败都会丢弃临时目录。两次都选择静止也可能符合协议，发布前请用自己的场景判断动作是否合适。

## 部署

复制整个新目录，继续调用 Godot 的 `worker.start(directory, worker_sha256)` 或 Unity 的 `Worker.Start(directory, workerSha256)`。适配器会校验固定的 DLL，并用 81 字节的 `StoryModel.sha256` 核对 `assets/story.gguf` 的长度和 SHA-256。请在目录之外可信的构建记录里保留 `manifestSha256`，核验安装目录时用它作依据。只固定程序哈希无法发现模型和校验记录同时被替换。分发前还需核对替换模型的许可及声明要求。

## 在游戏里试用候选模型

随包示例固定了原版程序的校验值。适配后的模型使用另一份工作程序。先按[公开源码指南](https://github.com/ehu66666y/gamecue-ai/blob/main/next/README.zh-CN.md)将原始开发包构建到 `.artifacts/edge10`。将 `$story` 设为准备好的 `GameCueStory` 目录路径，`$pin` 设为可信构建记录中保存的**清单摘要**。该值来自上面的 `build["manifestSha256"]` 或已核验的[候选包](../ADAPT.zh-CN.md)中的 `storyManifestSha256`。

```powershell
python -X utf8 -I -B -S next/stage_story.py --kit .artifacts/edge10 --story $story --manifest-sha256 $pin --out .artifacts/story-demo
```

从仓库根目录执行，输出请用新目录。脚本复核整个目录，将示例副本绑定到已核验的程序，并把摘要写入 `binding.json`。这一步不运行推理。打开生成的 Godot 工程或按源码指南接入 Unity。试播一句台词，中途打断，检查迟到的答复是否会改写角色历史。
