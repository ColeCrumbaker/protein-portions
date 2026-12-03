param([string]$HermesDirectory = '')
$ErrorActionPreference = 'Stop'
if (-not $HermesDirectory) {
    if ($env:HERMES_HOME) {
        $HermesDirectory = $env:HERMES_HOME
    } else {
        $HermesDirectory = Join-Path $env:LOCALAPPDATA 'hermes'
    }
}
$projectDirectory = Split-Path -Parent $PSScriptRoot
$source = Join-Path $projectDirectory 'skill\SKILL.md'
$destination = Join-Path $HermesDirectory 'skills\protein-portions'
if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw 'skill/SKILL.md is missing.' }
New-Item -ItemType Directory -Path $destination -Force | Out-Null
$installed = Join-Path $destination 'SKILL.md'
if (Test-Path -LiteralPath $installed) {
    $backup = Join-Path $destination ('SKILL.md.backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
    Copy-Item -LiteralPath $installed -Destination $backup
}
Copy-Item -LiteralPath $source -Destination $installed
Write-Output 'Installed protein-portions as SKILL.md. Start a fresh Hermes session using the README command.'
