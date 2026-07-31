[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("Codex", "Claude", "Both")]
    [string]$Target,
    [switch]$CheckOnly,
    [string]$CodexExecutable,
    [string]$ClaudeExecutable
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = [System.IO.Path]::GetFullPath($PSScriptRoot)
$codexInstaller = Join-Path $repoRoot "scripts\install-codex.ps1"
$claudeInstaller = Join-Path $repoRoot "scripts\install-claude.ps1"

foreach ($installer in @($codexInstaller, $claudeInstaller)) {
    if (-not (Test-Path -LiteralPath $installer -PathType Leaf)) {
        throw "Missing host installer: $installer"
    }
}

if ($Target -in @("Codex", "Both")) {
    & $codexInstaller -RepoRoot $repoRoot -CheckOnly:$CheckOnly `
        -CodexExecutable $CodexExecutable
}
if ($Target -in @("Claude", "Both")) {
    & $claudeInstaller -RepoRoot $repoRoot -CheckOnly:$CheckOnly `
        -ClaudeExecutable $ClaudeExecutable
}

if ($CheckOnly) {
    Write-Host "Preflight check passed for target: $Target"
}
else {
    Write-Host "Academic Paper Plugin installation completed for target: $Target"
}
