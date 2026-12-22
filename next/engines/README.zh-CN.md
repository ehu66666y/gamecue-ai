# 把 GameCue AI 0.9.7 放进自己的项目

[English](README.md) · [换模型](https://github.com/ehu66666y/gamecue-ai/blob/v0.9.7/next/Developer/ADAPT.zh-CN.md) · [用自己的关卡测试](https://github.com/ehu66666y/gamecue-ai/blob/v0.9.7/next/Developer/ROLES.zh-CN.md)

[Godot 插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-Godot-0.9.7.zip) · [Godot 独立示例](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-Godot-Example-0.9.7.zip) · [Unity 本地包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/com.lsm.gameai-0.9.7.tgz) · [SHA-256 校验表](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/SHA256SUMS.txt)

先在空工程或副本里试。两个引擎使用同一份本地口令分类器。只需安装对应引擎的一个包。已有 0.8 插件、旧的 LSM.GameAI 程序集或手动复制的脚本时，请先在副本上核对迁移范围。同名程序集或旧脚本不能并存。0.8 的工具和旧示例另放在[兼容资源包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-compatibility.zip)。

## Godot 4.8

- **马上试玩**。将名称含 Example 的 ZIP 解压到空目录，导入其中的 `project.godot`。按 F5 启动工作台。也可以打开 `samples/gamecue_desk.tscn` 后按 F6 试物料台。
- **接入现有项目**。另一个 Godot ZIP 只有 `addons/gamecue_ai` 和 `addons/gamecue_reader`。把它们一起放到工程根目录下的 `addons`。没有编辑器插件要启用，不会替换项目设置。若只想试物料台，可以从示例工程复制 `samples` 到相同位置，先检查有无同名文件。
- 导出游戏时，把 `addons/gamecue_reader/speech.bin` 包含在非资源文件过滤器里。用导出的游戏重测第一句话和停止操作。

## Unity 2022.3

1. 在 Package Manager 点加号，选择 **Add package from tarball**，选择下载的 `.tgz` 文件。不要解包进 Assets。
2. 在 GameCue AI 的 Samples 页签导入 **GameCue scenes**。在空场景新建空物体，添加 **GameCue → Stock Desk**，进入 Play Mode。默认从 Resources 读取 GameCueLab。中文界面需要指定含中文字形的字体。
3. 运行时代码位于程序集 `LSM.GameAI`。使用独立程序集定义的项目须显式引用它。旧的同名 Resources 模型会导致加载歧义。

## 先试一次误选和撤销

在物料台输入“给线轴架贴签。”。线轴架不可见时，角色不能把标签贴在线轴上。显示线轴架，再次预览。第 1 步只预留物体。按 Esc，检查第 2 步不能再写入。重新预览、确认，再执行第 2 步，只有线轴架应改变一次。用这条流程替换成自己关卡中两个容易混淆的物体。

这是刻意简化的教学例子。游戏仍须校验权限、目标实例、时效和玩家接管。接入局部感知、习惯动作与指代复核时，先在宿主验证。包内没有云端凭据、生成式模型或原生推理进程。基础交互可离线运行。

## 给同伴加一次回头观察

两个引擎包都已包含 `TideProbe` 和 `ObservationForecast`。在源码的 `next/Developer` 目录运行 `python -I -B -S latent/run.py --verify --model paired --export tide.bin`，将得到的文件作为字节数组交给角色。Godot 从 `res://addons/gamecue_reader/tide_probe.gd` 加载脚本，Unity 使用 `LSM.GameAI.Cooperation.TideProbe`。若在 Unity 中通过 `TextAsset` 读取，把文件改名为 `tide.bytes` 后再导入，使用 `TextAsset.bytes`。

[航标灯示例](https://github.com/ehu66666y/gamecue-ai/blob/v0.9.7/next/Developer/latent/README.zh-CN.md)里，角色只能看到部分灯光。先传入这次能看到的方向和读数，下一次实际采样后再检查变化。游戏可以让角色回头看一眼。灯光被遮挡时，角色不会凭空得知背后发生了什么。这个小模型只适用于示例中定义的传感器，其他场景须先验证自己的观测规律。

## 从仓库打包

在仓库根目录用 Python 3.11 或更高版本执行。前两步使用新目录。最后一步重新生成并逐字节核对同一环境下的压缩包。

```sh
python -I -B -S -X utf8 next/build.py --out .artifacts/edge10
python -I -B -S -X utf8 next/export_engines.py --kit .artifacts/edge10 --out .artifacts/engines
python -I -B -S -X utf8 next/export_engines.py --kit .artifacts/edge10 --out .artifacts/engines --check
```

在仓库根目录运行 `python -I -B -S -X utf8 next/test_engines.py --kit .artifacts/edge10 --out .artifacts/engine-check` 时，脚本用 .NET 10 运行包里的中英文物料台逻辑。加上 `--engine` 和 Godot 4.8 的路径，验证空项目、五个场景和 GDScript。Windows 上加 `--editor` 和 Unity 2022.3 的路径，可编译全部示例并用配套 Mono 执行托管测试。后者不启动 Unity 编辑器，不能证明包管理器导入、Play Mode 或导出设备已通过。

LSM · Apache-2.0。AI 辅助了测试流程优化、绘图及部分代码开发。
