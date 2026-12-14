# Scene reference checks

[Guide](../../docs/SCENE-REFERENCE.md) · [中文说明](../../docs/SCENE-REFERENCE.zh-CN.md) · [C# example](Shelf.cs) · [Godot example](shelf.gd)

Run from the repository root with Python, the .NET 10 SDK and Godot 4.8 already installed.

```powershell
python tests/scene_reference/run.py
python tests/scene_reference/run.py --engine dotnet
python tests/scene_reference/run.py --engine godot --godot "C:\Tools\Godot\Godot_console.exe"
```

The default run compares both engines and looks for the console executable under `.artifacts/godot-4.8`. Pass `--godot` to use another installed executable. The runner stages only the required sources in a temporary directory under `.artifacts/spatial08`, clears package sources for that build and removes the temporary project on exit.

The C# library builds with C# 8 and .NET Standard 2.1, then runs under .NET 10. Godot runs the same synthetic cases headlessly. Every layout is reversed with fresh ranks, and the public choice array runs in the opposite order to the ranks. The runner compares the expected choice or abstention reason and all seven diagnostic fields across engines. Native checks cover malformed inputs, copied requests, frozen publications, review disagreement and the worked shelf example.

The last three figures per engine are local arithmetic means in microseconds. They cover resolution, voting on published rows, and publishing plus voting. Each uses 32 warm-up calls and 512 timed calls on eight choices. Process startup, permission checks and rendering are outside the timing. These measurements describe this machine only.

The same replay also checks the optional conversational evidence reader. It reverses the permission set, compares diagnostics with and without publication, rejects unbound and stale votes, and tests missing corners, unsupported relative anchors, numeric names, whole-word boundaries and final refusals. Only the strict parser is timed here. See [the attribute study](../../benchmarks/attribute08/README.md) for paired ballot costs.
