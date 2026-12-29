[CmdletBinding()]
param(
    [switch]$SkipTests
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$marketplacePath = Join-Path $repoRoot ".agents\plugins\marketplace.json"
$claudeMarketplacePath = Join-Path $repoRoot ".claude-plugin\marketplace.json"
$pluginRoot = Join-Path $repoRoot "plugins\academic-paper-plugin"
$manifestPath = Join-Path $pluginRoot ".codex-plugin\plugin.json"
$claudeManifestPath = Join-Path $pluginRoot ".claude-plugin\plugin.json"
$schemaPath = Join-Path $pluginRoot "schemas\paper-input.schema.json"
$schemaPaths = @(
    $schemaPath,
    (Join-Path $pluginRoot "schemas\experiment-gap-matrix.schema.json"),
    (Join-Path $pluginRoot "schemas\supplement-experiment-backlog.schema.json"),
    (Join-Path $pluginRoot "schemas\demo-manifest.schema.json")
)
$skillsRoot = Join-Path $pluginRoot "skills"
$expectedSkills = @(
    "experiment-readiness-review",
    "paper-intake",
    "paper-orchestrator",
    "paper-auditor",
    "method-system-figure",
    "song-paper",
    "academic-anti-defensive-writing",
    "nature-writing",
    "scientific-writing",
    "nature-citation",
    "nature-polishing",
    "nature-figure",
    "nature-reviewer"
)

foreach ($requiredFile in @(
    $marketplacePath,
    $claudeMarketplacePath,
    $manifestPath,
    $claudeManifestPath
) + $schemaPaths) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Missing required file: $requiredFile"
    }
}

$marketplace = Get-Content -Raw -Encoding UTF8 -LiteralPath $marketplacePath | ConvertFrom-Json
$claudeMarketplace = Get-Content -Raw -Encoding UTF8 -LiteralPath $claudeMarketplacePath |
    ConvertFrom-Json
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath $manifestPath | ConvertFrom-Json
$claudeManifest = Get-Content -Raw -Encoding UTF8 -LiteralPath $claudeManifestPath |
    ConvertFrom-Json
foreach ($currentSchemaPath in $schemaPaths) {
    Get-Content -Raw -Encoding UTF8 -LiteralPath $currentSchemaPath |
        ConvertFrom-Json |
        Out-Null
}

if ($marketplace.name -ne "academic-paper-tools") {
    throw "Unexpected Marketplace name: $($marketplace.name)"
}
if ($manifest.name -ne "academic-paper-plugin") {
    throw "Unexpected plugin name: $($manifest.name)"
}
if (
    $claudeManifest.name -ne $manifest.name -or
    $claudeManifest.version -ne $manifest.version
) {
    throw "Codex and Claude Code plugin identities do not match."
}
if (
    $claudeMarketplace.name -ne $marketplace.name -or
    $claudeMarketplace.plugins[0].source -ne "./plugins/academic-paper-plugin" -or
    $claudeMarketplace.plugins[0].version -ne $manifest.version
) {
    throw "Claude Code Marketplace identity or source is invalid."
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

$legacyMatches = Get-ChildItem -LiteralPath $pluginRoot -Recurse -File |
    Where-Object { $_.Extension -in @(".md", ".json", ".py", ".yaml", ".yml") } |
    Select-String -Pattern "Academic-Paper-Agent|academic-paper-agent|paper_agent\.py"
if ($legacyMatches) {
    throw "Legacy plugin identity remains in source: $($legacyMatches[0].Path)"
}

$runtimeScripts = @(
    Get-ChildItem -LiteralPath (Join-Path $pluginRoot "scripts") -File |
        Where-Object { $_.Name -match "^paper_.*\.py$" }
)
$requirementsPath = Join-Path $pluginRoot "requirements.txt"
if (-not (Test-Path -LiteralPath $requirementsPath -PathType Leaf)) {
    throw "Missing Python requirements: $requirementsPath"
}
& python -c "from importlib.metadata import version; print(version('jsonschema'), version('bibtexparser'))"
if ($LASTEXITCODE -ne 0) {
    throw "Missing required Python dependency: jsonschema or bibtexparser. Install requirements.txt first."
}
if (
    $runtimeScripts.Count -ne 1 -or
    $runtimeScripts[0].Name -ne "paper_plugin.py"
) {
    throw "paper_plugin.py must be the only deterministic controller entrypoint."
}

& python (Join-Path $repoRoot "scripts\generate-skill-lock.py") --check
if ($LASTEXITCODE -ne 0) {
    throw "skill-lock.json verification failed."
}

$claudeCommand = Get-Command "claude" -ErrorAction SilentlyContinue
if ($claudeCommand) {
    & $claudeCommand.Source plugin validate --strict $repoRoot
    if ($LASTEXITCODE -ne 0) {
        throw "Claude Code Marketplace validation failed."
    }
    & $claudeCommand.Source plugin validate --strict $pluginRoot
    if ($LASTEXITCODE -ne 0) {
        throw "Claude Code plugin validation failed."
    }
}

if (-not $SkipTests) {
    & python -m unittest discover -s (Join-Path $repoRoot "tests") -v
    if ($LASTEXITCODE -ne 0) {
        throw "Automated tests failed."
    }
}

Write-Host "Package verification passed."
