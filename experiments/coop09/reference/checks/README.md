# Public noun and receipt checks

Run from the repository root with the existing `.artifacts/coop09-router/speech.bin`.
The first command needs Python and the .NET 10 SDK. The second also runs headless
Godot and Unity's bundled Roslyn compiler and Mono runtime. It never opens the Unity editor.

```powershell
python -B experiments/coop09/reference/checks/glossary.py
python -B experiments/coop09/reference/checks/glossary.py --engine '.artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe' --editor 'C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe'
```

The runner builds a temporary `pair` reader under `.artifacts/coop09-refchecks` with
`scope.variant` and `capture.prepare`. Both probes use their own small examples.
They read no evaluation requests and write no benchmark results.

Each host must pass 163 checks. When the room contains only a spool (线轴), an
unregistered spool rack (线轴架) can still yield the shorter preview. Registering
the longer noun must produce `clarify/check_reference` without a target, verb,
token or disclosed noun. During preview and again after confirmation, the probes
replace or remove the glossary, or cancel the request. They retry each stale
ticket. Cancellation must also win in a sentence naming an unavailable rack.
Only a newly visible rack may cause a write, exactly once per language.

The direct vocabulary checks cover whole ASCII words, punctuation, case, repeated
spaces, alias visibility, the 4096-entry limit before deduplication, UTF-16
widths, embedded controls and reserved markers.

**Input limits in the measured reader.** All three runtimes accept leading tabs
and trailing newlines after trimming. Godot can accept a whitespace-only U+3000
or NBSP entry and miss a name padded with U+3000 that .NET and Mono recognize.
Reject raw controls and normalize surrounding Unicode whitespace before use.
These edge cases were checked separately and are outside the 163 passing checks.
