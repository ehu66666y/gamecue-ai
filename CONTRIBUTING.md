# 构建、验证与 GitHub 发布准备

本项目由 LSM 创建，采用 [Apache-2.0](LICENSE) 许可。提交前确认你有权提供相关代码、文档或素材。除非明确另有说明，为纳入本项目而有意提交的贡献适用 Apache-2.0 第 5 条。引用第三方内容时记录来源和条款，不要移除适用声明。

GameCue AI is licensed under [Apache-2.0](LICENSE). Only submit work you have the right to contribute. Section 5 governs contributions intentionally submitted for inclusion unless expressly stated otherwise. Retain applicable notices and document third-party sources.

## GameCue AI 1.0.0

[Build 1.0 from source](v1/README.md) · [从源码构建 1.0](v1/README.zh-CN.md) · [Replay methodology](v1/release/README.md)

Use `v1/build.py` and `v1/export.py` to produce the current engine packages. The `next` directory is the pinned 0.9.7 input. The root solution and `scripts/package.py` still check the 0.8 compatibility tree. Keep earlier measurements intact.

1.0 的源码组装和导出入口在 `v1` 下。`next` 提供固定的 0.9.7 输入，根目录解决方案和旧打包脚本继续验证 0.8 兼容接口。请保留原始测试记录。

## 从干净的检出目录开始

使用 .NET 10 SDK 与 Python 3.11 或更高版本。NuGet.Config 清空外部包源，项目只使用 SDK、共享框架与 Python 标准库。测试会短暂启动隔离的回环服务，使用随机可用端口和固定测试数据，不访问外部模型服务。

```powershell
dotnet restore GameCueAI.sln --configfile NuGet.Config
dotnet build GameCueAI.sln -c Release --no-restore
dotnet tests/GameAI.Tests/bin/Release/net10.0/GameAI.Tests.dll
dotnet tests/perception/bin/Release/net10.0/Perception.Tests.dll
dotnet tests/coordination/bin/Release/net10.0/Coordination.Tests.dll
dotnet tests/GameAI.Review.Tests/bin/Release/net10.0/GameAI.Review.Tests.dll
python tests/review_transport.py
python -B tests/review_qualify.py
python -B tests/review_record.py
python tests/scene_reference/run.py --engine dotnet
python examples/coordination/run.py
python tests/worldcheck.py
python examples/worldcheck/run.py
python tests/integration.py
python tests/bundles.py
python tests/fit.py
python tests/motion.py
python tests/drafts.py
python tests/behavior.py
python tools/gamecue_fit/behavior.py --check
python tests/cuepack.py
python benchmarks/replay_room.py --check
python tests/package_assets.py
python benchmarks/field_audit.py --check
python benchmarks/runtime_figures.py --check
python benchmarks/crowd.py --check
python benchmarks/overview.py --check
python benchmarks/turns.py --check
python benchmarks/motion.py --check
python benchmarks/resource_report.py --check
python tests/package_fitted.py
python benchmarks/run_locked.py --check
python benchmarks/render.py --check
python benchmarks/compare.py --check
python scripts/package_press.py
python scripts/package.py
python tests/package_release.py
python -B tests/edge_study.py
python -B scripts/package_edge.py --out .artifacts/ci-edge-study --check
```

完整检查清单随仓库的 `.github/workflows/ci.yml` 更新。上面列出常用检查。0.8 新增的专项包单独复算，输入文件及 SHA-256 逐一列在 `scripts/edge-study.txt`。保留原始失败记录和旧版源码快照。改动模型、提示或阈值后，用新数据评测，不能重写旧测试结果。

测试程序是零依赖可执行工程。不要用 `dotnet test` 的空结果作为通过依据。打包后在 `dist/<版本>/` 下生成 Unity tgz、Godot 插件与独立示例 ZIP、桌面工具 ZIP、独立实测附加包和 SHA256SUMS.txt。脚本会重建同版本的开发包，解压附加包并独立校验图表，不会上传或发布。

## Godot 和原生交付检查

常规 CI 在 Python 3.12 下复算签入的数据和报告，在本地重新拟合[行为头](docs/BEHAVIOR.md)并核对示例包。它不下载 Godot 或模型，不运行原生推理，不创建玩家包。无引擎执行 `tests/cuepack.py` 会跳过实景回放。保持文本资源为 UTF-8，按 `.gitattributes` 保留换行格式，避免影响归档校验。

完成 .NET 构建后运行 `python tests/godot_integration.py --engine $engine`，其中 `$engine` 指向 Godot 4.8 标准版控制台程序。脚本复制工程和两个行为 CSV 到临时目录，检查自动注册、界面、会话、[导航](docs/NAVIGATION.md)、留出样例回放、超时和桥接。群体测试和 Cuepack 的双场景回放使用仓库源码，各自生成独立工程。集成脚本会调用下面两条命令，排查失败时可单独运行。

```powershell
python benchmarks/crowd.py --engine $engine --test
python tests/cuepack.py --engine $engine
```

带权重的玩家包按[打包说明](docs/BUNDLING.md)单独构建与测试。

## 可选 Unity 检查

Windows 上已安装 Unity 2022.3 时可以分别做编译检查和编辑器验证。后者需要有效的 Unity 编辑器许可，脚本在 .artifacts 下创建一次性空工程，只复制当前包与渡口示例。

```powershell
$editor = 'C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe'
python tests/unity_compile.py --editor $editor
python tests/unity_smoke.py --editor $editor
```

第一条命令还会使用配套 Mono 运行不涉及场景的托管测试。两条命令均不包含可选第三方 LLMUnity。新增推理后端应在目标设备上测加载、连续请求、切场景、挂起恢复、超时与释放。记录模型文件摘要、设备、运行时版本、档位以及是否发生回退。

## 修改清单

- 核心保持 C# 8 与 .NET Standard 2.1 兼容，放在 packages/com.lsm.gameai/Runtime，Unity 和 SDK 使用同一份源码。
- 保持 API、OpenAPI、CLI、引擎示例和测试同步。破坏兼容性的变更使用新协议版本。
- 更新版本时同步 Directory.Build.props、package.json、Godot 插件和示例、OpenAPI、README 和 CHANGELOG。Unity、Godot、工具包和 Windows 玩家包中的 LICENSE 和 NOTICE 内容应与仓库根目录一致。
- 不要提交模型权重、用户对话、令牌、存档或生成的私有草稿。提交前检查暂存区、文件体积和作者信息。
- GitHub Actions 在 Windows、Linux、macOS 执行构建和验证。仅非拉取请求的 Linux 作业保存临时包，工作流不创建 Release，不推送分支。
- 用你自己的 Git 身份提交。希望贡献记录关联到个人主页时，请使用与账号关联的邮箱，或使用 GitHub 提供的 [noreply 隐私地址](https://docs.github.com/en/account-and-profile/reference/email-addresses-reference)。
