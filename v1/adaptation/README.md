# GameCue AI 1.0 developer model swaps

[English guide](overlay/SWAP.md) · [简体中文使用说明](overlay/SWAP.zh-CN.md)

Merge the **contents** of `overlay/` into the developer bundle root after staging `next/Developer` and before generating the distribution checksum list. All files are additions. Preserve `adapt.py`, `adapt.cmd`, `adaptation/`, `autofit/`, `autostory/`, `checks/check_adapt12.py` and the original SDK pins. The executable entry points in the resulting Developer directory are `swap.py` and `swap.cmd`. Keep private Models, Project, Tools and Builds directories out of source archives.

在已有 `Developer` 目录上合并 `overlay/` 内的相对路径，再生成开发包清单。原有适配工具、自动构建入口和协议摘要保持不变。源代码测试会在临时目录组合两个目录，跳过本机的模型、项目数据、缓存和工具。

## Use the source checkout

The source command resolves the trusted adapter in `next/Developer` directly. Defaults for Models, Project and Builds are relative to that Developer directory. For a separate inbox or cache, pass `--models` and `--state`.

在仓库根目录可直接使用以下命令，不需要先打包。默认只读。源码版没有附带的原生运行库。

```powershell
python -I -X utf8 -B -S v1/adaptation/run.py --plan --lang en
```

## Source regression

Run at the repository root with Python 3.11 or newer. The portable suite runs the existing direct-head checks and a separate synthetic-host integration suite. It does not require model files, inference, an installed package or a network connection.

```powershell
python -I -X utf8 -B -S v1/adaptation/check.py
```

For an optional real GCG1 motion round trip, supply the path to a trusted packaged DevKit containing `SHA256SUMS.txt` and use a local .NET 10 SDK. The test reads the bundled gesture bytes, checks a cold plan, builds in private temporary storage, renames the input, verifies reuse, refreshes and verifies the active candidate.

```powershell
python -I -X utf8 -B -S v1/adaptation/check.py --managed-kit D:\Cue\Developer\DevKit
```

Use `--scratch` to select an existing parent for the temporary directories. The optional SDK test uses only the kit you specify.

## Integration contract

`swap.py` delegates every mutating mode and verification directly to `adapt.adapt`. The planner calls the existing dry adapter, checks task data with Fit v1 and reads sealed rows using the existing SQLite cache reader. It requests each address from the actual producer at its first lookup. A cache miss cannot enter the fitting branch. With all heads and policies available, a read-only projection serializes the production artifact before consulting validation. A future change to the order of producer lookups should fail the regression before packaging. Test the projection against the actual selected kit whenever the export receipt layout, adapter identity or training protocol changes.
