# 在自己的项目里使用 GameCue AI 1.0.0-rc.1

[English](README.md)

先在测试工程中安装对应引擎的一个包。升级前备份已有接入。工程中只保留一份读者、资源与 `LSM.GameAI` 程序集。使用内置命令模型时，玩家无需安装 Python 或联网。

## Godot 4.8

- **试玩**。将名称含 Example 的 ZIP 解压到空目录，导入 `project.godot` 并按 F5。单独体验物料台可打开 `samples/gamecue_desk.tscn` 后按 F6。
- **加入已有工程**。从较小的 ZIP 复制 `addons` 下的两个目录。无需启用编辑器插件或注册自动加载。保留原来的 `project.godot`，将 `addons/gamecue_reader/speech.bin` 加入非资源文件导出过滤器。
- 开始输入时调用 `port.begin(tick)`，把同一份草稿交给 `port.submit(draft, text, tick)`。按上一个选项时调用 `port.revisit_previous(tick)`，新预览仍需确认。

## Unity 2022.3

1. 把 `.tgz` 放在 Assets 目录外。打开 Package Manager，选择 **+ → Add package from tarball**。
2. 从 Samples 导入 **GameCue scenes**。新建空场景，给空物体添加 **GameCue → Stock Desk**，进入 Play Mode。中文界面需指定含中文字形的字体。保留一份 `GameCueLab` 资源。
3. 自定义程序集要引用 `LSM.GameAI`。把 `port.Begin(tick)` 的结果交给 `port.Submit(draft, text, tick)`。要回到上一个选择，调用 `port.RevisitPrevious(tick)` 取得新预览。

## 先测一次反悔

在物料台输入“Label the spool rack.”。隐藏线轴架时，不能误给线轴贴标。恢复架子，查看预览，确认第一步，按 Esc。第二步应不能再生效。重新输入并完成两步后，只有架子发生一次变化。再用游戏内两个容易混淆的物体和导出包各试一次。

物料台是方便理解流程的小例子。感知、时钟、权限、物理和最终写入都由宿主管理。`DialoguePort` 默认允许两次追问，可设为 2 到 16 次。单说“撤销”清空待办，已生效的动作由游戏自己的事务系统负责回退。

引擎包包含 `GesturePerformance`、`TideProbe` 和 `ObservationForecast`。配套 Developer 开发包提供第三声铃示例、制作工具、本地换模计划和 Skill。引擎包不含生成模型权重、推理服务或凭据。

作者 LSM。测试设计与流程优化、绘图、文档和部分实现使用 AI 辅助。
