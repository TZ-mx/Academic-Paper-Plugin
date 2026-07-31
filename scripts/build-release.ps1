[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$manifestPath = Join-Path $repoRoot "plugins\academic-paper-plugin\.codex-plugin\plugin.json"
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath $manifestPath | ConvertFrom-Json
$buildRoot = Join-Path $repoRoot "build\release"
$distRoot = Join-Path $repoRoot "dist"
$archivePath = Join-Path $distRoot "Academic-Paper-Plugin-$($manifest.version).zip"
$resolvedRepoRoot = [System.IO.Path]::GetFullPath($repoRoot).TrimEnd("\")
$resolvedBuildRoot = [System.IO.Path]::GetFullPath($buildRoot).TrimEnd("\")

& (Join-Path $PSScriptRoot "verify-package.ps1")
if ($LASTEXITCODE -ne 0) {
    throw "Pre-release verification failed."
}
if (-not $resolvedBuildRoot.StartsWith("$resolvedRepoRoot\", [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Build directory is outside the repository: $resolvedBuildRoot"
}

if (Test-Path -LiteralPath $buildRoot) {
    Remove-Item -LiteralPath $buildRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $buildRoot -Force | Out-Null
New-Item -ItemType Directory -Path $distRoot -Force | Out-Null

$releaseEntries = @(
    ".agents",
    ".claude-plugin",
    "CHANGELOG.md",
    "licenses",
    "plugins",
    "scripts",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "README.md",
    "README.en.md",
    "install.ps1"
)
foreach ($entry in $releaseEntries) {
    $source = Join-Path $repoRoot $entry
    if (-not (Test-Path -LiteralPath $source)) {
        throw "Missing release content: $source"
    }
    Copy-Item -LiteralPath $source -Destination $buildRoot -Recurse -Force
}

$bytecodeFiles = Get-ChildItem -LiteralPath $buildRoot -Recurse -File |
    Where-Object { $_.Extension -in @(".pyc", ".pyo") }
foreach ($bytecodeFile in $bytecodeFiles) {
    Remove-Item -LiteralPath $bytecodeFile.FullName -Force
}
$cacheDirectories = Get-ChildItem -LiteralPath $buildRoot -Recurse -Directory |
    Where-Object { $_.Name -eq "__pycache__" } |
    Sort-Object { $_.FullName.Length } -Descending
foreach ($cacheDirectory in $cacheDirectories) {
    Remove-Item -LiteralPath $cacheDirectory.FullName -Recurse -Force
}

if (Test-Path -LiteralPath $archivePath) {
    Remove-Item -LiteralPath $archivePath -Force
}
Compress-Archive -Path (Join-Path $buildRoot "*") -DestinationPath $archivePath
Write-Host "Release archive created: $archivePath"
