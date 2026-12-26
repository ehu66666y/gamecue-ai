# GameCue AI 1.0 developer model swaps

[English guide](overlay/SWAP.md) · [简体中文使用说明](overlay/SWAP.zh-CN.md)

Use the [1.0 builder](../build.py). It assembles a fixed list of modules and applies the audited encoder and model-swap changes before writing checksums.

使用 [1.0 构建器](../build.py)。它会按固定清单组装模块，在生成开发包摘要前应用换模和编码器修改。

## Use the source checkout

The source CLI stages only the required scripts in a private temporary directory. Models, Project and Builds still default to the corresponding directories under `next/Developer`. A plan leaves those directories unchanged.

在仓库根目录可直接运行。源码入口会把运行所需的程序组装到私有临时目录。模型、配置和缓存的默认位置仍在 `next/Developer` 下。预检不会改动它们。源码版没有附带原生运行库。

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
