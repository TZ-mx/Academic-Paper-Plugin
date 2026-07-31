[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$RepoRoot,
    [switch]$CheckOnly,
    [string]$ClaudeExecutable
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
$marketplacePath = Join-Path $repoRoot ".claude-plugin\marketplace.json"
$pluginRoot = Join-Path $repoRoot "plugins\academic-paper-plugin"
$pluginManifestPath = Join-Path $pluginRoot ".claude-plugin\plugin.json"
$marketplaceName = "academic-paper-tools"
$pluginId = "academic-paper-plugin@academic-paper-tools"

if ($ClaudeExecutable) {
    $claudeProgram = $ClaudeExecutable
}
else {
    $claudeCommand = Get-Command "claude" -ErrorAction Stop
    $claudeProgram = $claudeCommand.Source
}

$versionOutput = & $claudeProgram --version 2>&1 | Out-String
if ($LASTEXITCODE -ne 0) {
    throw "Claude Code cannot run: $claudeProgram"
}
$versionMatch = [regex]::Match($versionOutput, "\d+(?:\.\d+){1,3}")
if (-not $versionMatch.Success) {
    throw "Cannot parse Claude Code version: $versionOutput"
}
$actualVersion = [version]$versionMatch.Value
$minimumVersion = [version]"2.1.218"
if ($actualVersion -lt $minimumVersion) {
    throw "Claude Code is too old: $actualVersion; required: $minimumVersion."
}
Write-Host "Claude Code: $actualVersion"

foreach ($requiredFile in @($marketplacePath, $pluginManifestPath)) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Missing Claude Code manifest: $requiredFile"
    }
}
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath $pluginManifestPath |
    ConvertFrom-Json

& $claudeProgram plugin validate --strict $repoRoot
if ($LASTEXITCODE -ne 0) {
    throw "Claude Code Marketplace validation failed."
}
& $claudeProgram plugin validate --strict $pluginRoot
if ($LASTEXITCODE -ne 0) {
    throw "Claude Code plugin validation failed."
}

if ($CheckOnly) {
    Write-Host "Claude preflight check passed. No Claude Code configuration was changed."
    exit 0
}

$marketplaces = & $claudeProgram plugin marketplace list --json |
    ConvertFrom-Json
$existingMarketplace = $marketplaces |
    Where-Object { $_.name -eq $marketplaceName }
if ($existingMarketplace) {
    $existingPath = [System.IO.Path]::GetFullPath($existingMarketplace.path)
    if ($existingPath -ne $repoRoot) {
        & $claudeProgram plugin marketplace remove $marketplaceName
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to remove the previous Claude Code Marketplace."
        }
        & $claudeProgram plugin marketplace add $repoRoot --scope user
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to register the updated Claude Code Marketplace."
        }
        Write-Host "Marketplace path updated: $existingPath -> $repoRoot"
    }
}
else {
    & $claudeProgram plugin marketplace add $repoRoot --scope user
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to register Claude Code Marketplace."
    }
}

$plugins = & $claudeProgram plugin list --json | ConvertFrom-Json
$installed = $plugins | Where-Object { $_.id -eq $pluginId }
if ($installed) {
    & $claudeProgram plugin uninstall $pluginId --scope user
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to remove the previous Claude Code plugin version."
    }
}
& $claudeProgram plugin install $pluginId --scope user
if ($LASTEXITCODE -ne 0) {
    throw "Failed to install the Claude Code plugin."
}

$verifiedPlugins = & $claudeProgram plugin list --json | ConvertFrom-Json
$verified = $verifiedPlugins |
    Where-Object {
        $_.id -eq $pluginId -and
        $_.version -eq $manifest.version -and
        $_.enabled -eq $true
    }
if (-not $verified) {
    throw "Post-install verification failed for $pluginId."
}

Write-Host "Academic Paper Plugin $($manifest.version) installed in Claude Code successfully."
