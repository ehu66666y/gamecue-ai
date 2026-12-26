# Independent two-panel assessment

[简体中文](README.zh-CN.md) · [Rules](PROTOCOL.md) · [Roles and formats](ROLES.md)

Use Python 3.11+ and the standard library. Real captures use the complete local Developer distribution, .NET SDK 10, the Godot 4.8 console executable and the Unity 2022.3 editor path. The editor itself never starts. The managed probe uses Unity’s compiler and bundled Mono. Use an approved local build. No network or package installation is needed.

The PowerShell examples run from the repository root. Set the variables to the actual package, installed engines, exclusion files and new evidence locations. Keep captures outside Developer and the source checkout. The ledger checker rejects missing, changed, extra and linked package files.

~~~powershell
$tool = 'v1/assessment/assess.py'
$developer = 'build/Developer'
$study = 'evidence/4ab'
$engine = $godotConsole
$editor = $unityEditor
~~~

### Windows temporary paths

Use a full local directory as the process temporary folder for all capture and replay commands. A Windows 8.3 alias such as `ADMINI~1` can resolve to a different name and trip the study's link check. The following statements affect only the current PowerShell process and its children. Use a clean shell for this procedure.

```powershell
$tempRoot = (New-Item -ItemType Directory -Force -Path 'evidence/scratch').FullName
$env:TMPDIR = $tempRoot
$env:TEMP = $tempRoot
$env:TMP = $tempRoot
```

## Rehearse on public inputs

Use new folders. This command copies the disclosed 3O/P inputs, seals six jobs, scores, verifies the ledger, then replays the full batch. A rehearsal stays marked as such. No prospective inputs are consulted. If available, include the original historical exclusion table with --deny. Do not use a table that already includes the two rehearsal panels.

~~~powershell
python -I -B -S -X utf8 $tool dry-run --study evidence/rehearsal --developer $developer --engine $engine --editor $editor --replay-out evidence/rehearsal-replay
python -I -B -S -X utf8 v1/assessment/test_assessment.py --rehearsal evidence/rehearsal
~~~

## Freeze before writing any prompts

Supply the historical exclusion list and every new development exposure. Repeat --deny as needed. Each JSON object has two arrays, scene and text, of lowercase SHA-256 fingerprints. Normalize by NFKC, casefold, keep only alphanumeric characters and encode in UTF-8. The live tool also incorporates the 16 published panels from 3A through 3P. Keep the printed freeze digest in an independent record. No private answers exist at freeze time.

~~~powershell
python -I -B -S -X utf8 $tool freeze --study $study --developer $developer --deny $priorDeny --deny $additionalDeny
~~~

Distribute role-only material to four independent sessions using the [role instructions](ROLES.md). Keep the study root with the coordinator. Authors produce A and B separately. The coordinator inspects only the open files, resolves structural and duplication problems, and then supplies each reviewer a separate copy of its assigned open directory. For an isolated initial check, append --panel A or --panel B to screen. Always screen both panels together before committing.

~~~powershell
python -I -B -S -X utf8 $tool screen --study $study
python -I -B -S -X utf8 $tool commit --study $study
~~~

The commitment hashes all 20 files as opaque bytes. Retain the printed procedure digest. Only open inputs are decoded during capture. For additional isolation, move predictions to a separate machine with a verified copy of the frozen code, the public files and the two commitment manifests. Keep the exact frozen documents, deny table and freeze.json there. Restore the original sealed and review directories to the scoring copy only after all captures have been sealed.

## Run, seal and score

A single command runs all missing jobs serially, verifies every job seal, commits evidence.json, scores from the original keys and independently recounts the result from the traces.

~~~powershell
python -I -B -S -X utf8 $tool run --study $study --developer $developer --engine $engine --editor $editor
~~~

For a strictly separated capture stage, use these commands instead of run. The six jobs may be collected individually. A completed job cannot be replaced. Open results only after seal succeeds.

~~~powershell
foreach ($panel in 'A','B') {
    foreach ($hostId in 'dotnet','godot','unity') {
        python -I -B -S -X utf8 $tool capture --study $study --developer $developer --panel $panel --host $hostId --engine $engine --editor $editor
        if ($LASTEXITCODE -ne 0) { throw 'Retain this incomplete attempt and investigate.' }
    }
}
python -I -B -S -X utf8 $tool seal --study $study
python -I -B -S -X utf8 $tool score --study $study
~~~

Keep the final ledger digest separately and supply it as $pin. Verify needs only Python, the unchanged assessment code and sealed study. Replay needs the frozen Developer package and all three hosts. It writes new traces, a per-job comparison and zero-based difference indices in a fresh directory, without replacing the original measurements.

~~~powershell
python -I -B -S -X utf8 $tool verify --study $study --pin $pin
python -I -B -S -X utf8 $tool replay --study $study --developer $developer --engine $engine --editor $editor --pin $pin --out evidence/4ab-replay
~~~

## Read the evidence

- REPORT.md summarizes individual host outcomes. results.json retains exact actions, omissions, false stops, reviewer disagreements, wrong proposals, dropped targets, paired changes and schedule-level effects. A failed original gate stays visible. Add --require-pass to return exit code 2 when qualification fails. Structural or replay errors fail independently.
- Each predictions/PANEL/HOST/ATTEMPT folder contains an attempt record, three ordered JSONL traces and its seal. The first JSONL line declares columns, timer frequency, setup ticks, warm ticks and the exact input digest. The final column is elapsed ticks. Raw scores, drops and disagreement indices start at zero. Port indices are schedule-major in procedure.json order.
- Keep the machine idle during measurement. Do not run other captures or heavy builds concurrently. The first interpretation may include JIT or cache costs. Setup is reported separately. P95 uses actual ticks with no rounding at the threshold. Warm timings and later replays never replace cold measurements.
- If infrastructure fails, keep the failed folder, identify the cause and retry only that incomplete job with capture and --retry-reason followed by a short non-sensitive explanation. The next numbered attempt preserves earlier files. Resume with run or finish manually. A measured timeout or poor answer in a completed job is a result, never a retry reason.
- File hashes detect changes relative to retained digests. They do not establish author independence or prevent a person with filesystem access from reading private keys. Enforce access separation outside the CLI.
