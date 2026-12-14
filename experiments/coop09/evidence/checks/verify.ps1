param([Parameter(Mandatory = $true)][string]$Godot)

$ErrorActionPreference = 'Stop'
$engine = (Resolve-Path -LiteralPath $Godot).Path
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../..')).Path
$work = Join-Path $root '.artifacts/coop09-evidence/verify'
$build = Join-Path $work 'build'
$game = Join-Path $work 'game'
$evidence = Join-Path $game 'evidence'
$project = Join-Path $PSScriptRoot 'Checks.csproj'

function Read-ClueCheckpoint([string[]]$Lines, [int]$Status) {
    $saves = @($Lines -cmatch '^CLUE_SAVE [0-9a-f]{408}$')
    if ($Status -ne 0 -or $saves.Count -ne 1 -or $Lines -match 'ERROR:' -or
        $Lines -cnotcontains 'CLUE_OK' -or $Lines -cnotcontains 'CLUE_TRACE 3322346320') {
        throw ($Lines -join [Environment]::NewLine)
    }
    return $saves[0].Substring(10)
}

New-Item -ItemType Directory -Force -Path (Join-Path $evidence 'checks') | Out-Null
Set-Content -LiteralPath (Join-Path $game 'project.godot') -Encoding Ascii -Value @(
    'config_version=5', '[application]', 'config/name="GameCue evidence checks"'
)
Copy-Item -LiteralPath (Join-Path $PSScriptRoot '../clue_journal.gd') -Destination $evidence
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'check.gd') -Destination (Join-Path $evidence 'checks')
dotnet restore $project --configfile (Join-Path $root 'NuGet.Config') --artifacts-path $build
if ($LASTEXITCODE -ne 0) { throw 'SDK restore failed' }
dotnet build $project --no-restore --configuration Release --artifacts-path $build --disable-build-servers
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }

$test = Join-Path $build 'bin/Checks/release_net10.0/Checks.dll'
$lines = dotnet $test 2>&1
$managed = Read-ClueCheckpoint $lines $LASTEXITCODE
$lines = & $engine --headless --path $game --script res://evidence/checks/check.gd -- $managed 2>&1
$scripted = Read-ClueCheckpoint $lines $LASTEXITCODE
$lines = dotnet $test $scripted 2>&1
$replayed = Read-ClueCheckpoint $lines $LASTEXITCODE
if ($managed -cne $scripted -or $managed -cne $replayed) { throw 'Checkpoint bytes diverged' }
Write-Output 'CLUE_CROSS_OK (204 bytes, trace 3322346320)'
