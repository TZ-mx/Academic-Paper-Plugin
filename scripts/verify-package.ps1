[CmdletBinding()]
param(
    [switch]$SkipTests
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$marketplacePath = Join-Path $repoRoot ".agents\plugins\marketplace.json"
$pluginRoot = Join-Path $repoRoot "plugins\academic-paper-plugin"
$manifestPath = Join-Path $pluginRoot ".codex-plugin\plugin.json"
$schemaPath = Join-Path $pluginRoot "schemas\paper-input.schema.json"
$skillsRoot = Join-Path $pluginRoot "skills"
$expectedSkills = @(
    "experiment-readiness-review",
    "paper-intake",
    "paper-orchestrator",
    "paper-auditor",
    "song-paper",
    "nature-writing",
    "scientific-writing",
    "nature-citation",
    "nature-polishing",
    "nature-figure",
    "nature-reviewer"
)

foreach ($requiredFile in @($marketplacePath, $manifestPath, $schemaPath)) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Missing required file: $requiredFile"
    }
}

$marketplace = Get-Content -Raw -Encoding UTF8 -LiteralPath $marketplacePath | ConvertFrom-Json
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath $manifestPath | ConvertFrom-Json
Get-Content -Raw -Encoding UTF8 -LiteralPath $schemaPath | ConvertFrom-Json | Out-Null

if ($marketplace.name -ne "academic-paper-tools") {
    throw "Unexpected Marketplace name: $($marketplace.name)"
}
if ($manifest.name -ne "academic-paper-plugin") {
    throw "Unexpected plugin name: $($manifest.name)"
}
if (@($marketplace.plugins).Count -ne 1) {
    throw "Marketplace must publish exactly one plugin."
}
if ($marketplace.plugins[0].name -ne $manifest.name) {
    throw "Marketplace and plugin manifest names do not match."
}

$actualSkills = Get-ChildItem -LiteralPath $skillsRoot -Directory |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName "SKILL.md") } |
    Select-Object -ExpandProperty Name
$missingSkills = @($expectedSkills | Where-Object { $_ -notin $actualSkills })
$unexpectedSkills = @($actualSkills | Where-Object { $_ -notin $expectedSkills })
if ($missingSkills.Count -gt 0) {
    throw "Missing bundled Skills: $($missingSkills -join ', ')"
}
if ($unexpectedSkills.Count -gt 0) {
    throw "Unexpected bundled Skills: $($unexpectedSkills -join ', ')"
}

$placeholderMatches = Get-ChildItem -LiteralPath $pluginRoot -Recurse -File |
    Where-Object { $_.Extension -in @(".md", ".json", ".yaml", ".yml") } |
    Select-String -Pattern "\[(TODO|TBD)[^\]]*\]" -CaseSensitive:$false
if ($placeholderMatches) {
    throw "Scaffold placeholder remains in plugin: $($placeholderMatches[0].Path)"
}

& python (Join-Path $repoRoot "scripts\generate-skill-lock.py") --check
if ($LASTEXITCODE -ne 0) {
    throw "skill-lock.json verification failed."
}

if (-not $SkipTests) {
    & python -m unittest discover -s (Join-Path $repoRoot "tests") -v
    if ($LASTEXITCODE -ne 0) {
        throw "Automated tests failed."
    }
}

Write-Host "Package verification passed."
