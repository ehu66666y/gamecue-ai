# 《第三声铃》Windows x64 独立包

[English](README.md) · [玩家说明](PLAY.zh-CN.md)

这套脚本从已组装好的 1.0 Developer 开发包生成 **performance 版《第三声铃》**。场景、动作、GCH1 习惯配置都来自指定的开发包。独立版增加灯笼印章图标、固定存档位置、可点击的手部状态和导出程序启动自检。带剧情审核的版本可按 F2 切换指挥方式。脚本不改开发包和已安装的引擎。

## 构建

使用 Windows x64、Python 3.11 以上标准库、Godot 4.8 stable 便携编辑器的两个原版程序及对应的 `windows_release_x86_64.exe`。把 `Godot-LICENSE.txt` 和 `Godot-COPYRIGHT.txt` 放在模板旁的 `licenses` 目录，或用 `--licenses` 指定已有声明目录。可选后台使用[对应版本的后台程序](../worker/README.zh-CN.md)及完整的 Windows x64 `GameCueStory` 目录。无需安装工具、启动服务或联网。

在仓库根目录执行，先将变量设为本机已经核验的输入路径。每次构建选择新的输出目录。

```powershell
python -X utf8 -I -B -S v1/chime/build.py --developer $developer --engine $godotConsole --template $windowsRelease --story $story --out $out --scratch $scratch --check --require-unicode-story
```

* `$developer` 指向含 `SHA256SUMS.txt`、`performance`、`habits` 和 `DevKit` 的 1.0 开发包。编辑器路径 `$godotConsole` 指向 `Godot_v4.8-stable_win64_console.exe`。
* 不传 `--story` 时只生成轻量 **Local**。传入后生成 **Local** 和 **Story** 两版。Story 包带配套的 1.0 后台程序、模型、CPU 运行库和全部声明，默认走剧情审核。按 F2 切换模式时保留已确认的手记。
* `$scratch` 指向可写的临时目录。构建在独立临时目录使用便携编辑器副本生成工程，资源嵌入未签名的独立程序。
* 发行文件是 ZIP、`SHA256SUMS.txt` 和 `packages.json`。版本号从开发包读取。压缩包内有中英文玩家说明、来源信息和逐文件校验表。独立的 `checks` 目录保存本机验收记录，日志可能带本机路径，公开前要核对。

## 重新验收压缩包

使用可信构建记录中的 SHA-256。验收会打开真实游戏窗口，全部输入都在游戏内部发送，不控制桌面或其他程序。请等验证窗口自行退出。

```powershell
python -X utf8 -I -B -S v1/chime/verify.py --archive $archive --sha256 $expectedHash --out $newReportDir --scratch $scratch
```

1. 核对压缩包摘要、逐文件清单、x64 程序、引擎版本和随包的可选后台组件。自检要求启动参数和带专用标记的临时用户目录同时匹配。
2. 在 1440 × 810 窗口中发送 Godot 按键和鼠标事件，核对语言切换、重音前打断、手部占用、点头和抬指的真实渲染回执、中途撤销和保存。按 R 清空本轮后退出。
3. 使用第二个游戏进程，以 960 × 540 启动后按 L 读档。核对两条手记、姿势归零、未重发请求和存档字节未改变。
4. Story 版额外检查首个 CPU 请求被取消、第二次给出真实答复、F2 双向切换。合法的 0 表示模型明确选择静止。随后仅移动测试用解压副本，验证中文目录下的行为。

验证器在含中文和空格的目录里再次取消第一个请求，要求第二次给出真实答复，并把回执与 `path-review.png` 对应的动作记录核对。切回本地后，抬手动作不得再触发请求，之前的存档也必须保持不变。完整构建请同时指定 `--story`、`--check` 和 `--require-unicode-story`，单独检查 Story 包时也可加最后一个参数。这项严格检查会把中文路径下的加载失败记为失败，即使本地模式仍能运行。

检查 `checks/Local` 和 `checks/Story` 的 JSON 报告与实际视口 PNG。测试覆盖指定机器的交互、动作与读档，不用于评判表演偏好、其他硬件速度或 Windows 签名。

## 更换后台版本

`integrity.py` 固定了编辑器、模板、Godot 声明、已审查的示例构建脚本和配套的 1.0 CPU 包摘要。替换审核程序时要先核对源码，再更新此处的 `WORKER`、`MANIFEST`，以及已组装开发包 `habits/play/sample/chime.gd` 中的 `SEAL`。声明有变化时另核对 `STORY_NOTICES`。更新开发包清单后重新进行完整启动检查，并同步两份 PLAY 指南的路径支持说明。编辑器、模板、模型、动态库和成品都放在源码目录之外。
