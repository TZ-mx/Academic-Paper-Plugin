[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$RepoRoot,
    [switch]$CheckOnly,
    [string]$CodexExecutable
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
$marketplacePath = Join-Path $repoRoot ".agents\plugins\marketplace.json"
$pluginManifestPath = Join-Path $repoRoot "plugins\academic-paper-plugin\.codex-plugin\plugin.json"
$marketplaceName = "academic-paper-tools"
$pluginId = "academic-paper-plugin@academic-paper-tools"
$legacyPluginId = "academic-paper-agent@academic-paper-tools"
$script:codexMode = ""
$script:codexProgram = ""
$script:marketplaceSourceRepaired = $false

function Test-CommandVersion {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Program,
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    try {
        $output = & $Program @Arguments 2>&1 | Out-String
        if ($LASTEXITCODE -ne 0) {
            return $null
        }
        return $output.Trim()
    }
    catch {
        return $null
    }
}

function Resolve-CodexAdapter {
    if ($CodexExecutable) {
        $version = Test-CommandVersion -Program $CodexExecutable -Arguments @("--version")
        if (-not $version) {
            throw "The specified Codex executable cannot run: $CodexExecutable"
        }
        $script:codexMode = "direct"
        $script:codexProgram = $CodexExecutable
        Write-Host "Codex adapter: direct ($version)"
        return
    }

    $codexCommand = Get-Command "codex" -ErrorAction SilentlyContinue
    if ($codexCommand) {
        $version = Test-CommandVersion -Program $codexCommand.Source -Arguments @("--version")
        if ($version) {
            $script:codexMode = "direct"
            $script:codexProgram = $codexCommand.Source
            Write-Host "Codex adapter: direct ($version)"
            return
        }
        Write-Host "Detected an inaccessible codex command; selecting the explicit npx adapter."
    }

    $npxCommand = Get-Command "npx" -ErrorAction SilentlyContinue
    if (-not $npxCommand) {
        throw "Neither an executable Codex CLI nor npx was found. Install Node.js 22+."
    }
    $npxVersion = Test-CommandVersion -Program $npxCommand.Source -Arguments @(
        "--yes",
        "@openai/codex@latest",
        "--version"
    )
    if (-not $npxVersion) {
        throw "npx is available but cannot execute @openai/codex@latest."
    }
    $script:codexMode = "npx"
    $script:codexProgram = $npxCommand.Source
    Write-Host "Codex adapter: npx ($npxVersion)"
}

function Invoke-CodexCommand {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    if ($script:codexMode -eq "direct") {
        $output = & $script:codexProgram @Arguments 2>&1 | Out-String
    }
    elseif ($script:codexMode -eq "npx") {
        $output = & $script:codexProgram --yes "@openai/codex@latest" @Arguments 2>&1 | Out-String
    }
    else {
        throw "The Codex command adapter is not initialized."
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Codex command failed: $($Arguments -join ' ')`n$output"
    }
    return $output.Trim()
}

function Repair-StaleCodexMarketplaceSource {
    param(
        [Parameter(Mandatory = $true)]
        [string]$RepoRoot
    )

    if ($env:CODEX_HOME) {
        $codexConfigRoot = [System.IO.Path]::GetFullPath($env:CODEX_HOME)
    }
    else {
        $userProfile = [System.Environment]::GetFolderPath(
            [System.Environment+SpecialFolder]::UserProfile
        )
        $codexConfigRoot = Join-Path $userProfile ".codex"
    }
    $configPath = Join-Path $codexConfigRoot "config.toml"
    if (-not (Test-Path -LiteralPath $configPath -PathType Leaf)) {
        return
    }

    $configText = [System.IO.File]::ReadAllText(
        $configPath,
        [System.Text.Encoding]::UTF8
    )
    $escapedMarketplaceName = [regex]::Escape($marketplaceName)
    $sectionPattern = [regex]::new(
        "(?ms)^\[marketplaces\.$escapedMarketplaceName\]\r?\n.*?(?=^\[|\z)"
    )
    $sectionMatch = $sectionPattern.Match($configText)
    if (-not $sectionMatch.Success) {
        return
    }

    $sourcePattern = [regex]::new(
        "(?m)^source\s*=\s*'(?<path>[^']*)'[^\S\r\n]*\r?$"
    )
    $sourceMatch = $sourcePattern.Match($sectionMatch.Value)
    if (-not $sourceMatch.Success) {
        return
    }

    $configuredSource = $sourceMatch.Groups["path"].Value
    $desiredSource = if ($RepoRoot.StartsWith("\\?\")) {
        $RepoRoot
    }
    else {
        "\\?\$RepoRoot"
    }
    if ($configuredSource -eq $desiredSource) {
        return
    }
    if (Test-Path -LiteralPath $configuredSource -PathType Container) {
        return
    }

    $updatedSection = $sourcePattern.Replace(
        $sectionMatch.Value,
        "source = '$desiredSource'",
        1
    )
    $updatedConfig = $configText.Remove(
        $sectionMatch.Index,
        $sectionMatch.Length
    ).Insert(
        $sectionMatch.Index,
        $updatedSection
    )
    [System.IO.File]::WriteAllText(
        $configPath,
        $updatedConfig,
        [System.Text.UTF8Encoding]::new($false)
    )
    $script:marketplaceSourceRepaired = $true
    Write-Host "Recovered stale Codex marketplace source: $configuredSource -> $desiredSource"
}

function Assert-MinimumVersion {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Program,
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments,
        [Parameter(Mandatory = $true)]
        [version]$Minimum,
        [Parameter(Mandatory = $true)]
        [string]$DisplayName
    )

    $output = Test-CommandVersion -Program $Program -Arguments $Arguments
    if (-not $output) {
        throw "Cannot run $DisplayName."
    }
    $match = [regex]::Match($output, "\d+(?:\.\d+){1,3}")
    if (-not $match.Success) {
        throw "Cannot parse the $DisplayName version: $output"
    }
    $actual = [version]$match.Value
    if ($actual -lt $Minimum) {
        throw "$DisplayName is too old: $actual; required: $Minimum."
    }
    Write-Host "${DisplayName}: $actual"
}

function Show-WorkflowCapability {
    param(
        [Parameter(Mandatory = $true)]
        [string]$CommandName,
        [Parameter(Mandatory = $true)]
        [string]$CapabilityName
    )

    if (Get-Command $CommandName -ErrorAction SilentlyContinue) {
        Write-Host "${CapabilityName}: detected"
    }
    else {
        Write-Host "${CapabilityName}: not detected (required only for its corresponding workflow stage)"
    }
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    throw "This installer supports Windows only."
}
if (-not (Test-Path -LiteralPath $marketplacePath -PathType Leaf)) {
    throw "Missing Marketplace manifest: $marketplacePath"
}
if (-not (Test-Path -LiteralPath $pluginManifestPath -PathType Leaf)) {
    throw "Missing plugin manifest: $pluginManifestPath"
}

$marketplace = Get-Content -Raw -Encoding UTF8 -LiteralPath $marketplacePath | ConvertFrom-Json
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath $pluginManifestPath | ConvertFrom-Json
if ($marketplace.name -ne $marketplaceName) {
    throw "Marketplace name mismatch: $($marketplace.name)"
}
if ($manifest.name -ne "academic-paper-plugin") {
    throw "Plugin name mismatch: $($manifest.name)"
}

$pythonCommand = Get-Command "python" -ErrorAction Stop
$nodeCommand = Get-Command "node" -ErrorAction Stop
Assert-MinimumVersion -Program $pythonCommand.Source -Arguments @("--version") `
    -Minimum ([version]"3.11") -DisplayName "Python"
Assert-MinimumVersion -Program $nodeCommand.Source -Arguments @("--version") `
    -Minimum ([version]"22.0") -DisplayName "Node.js"
Resolve-CodexAdapter

Show-WorkflowCapability -CommandName "pdflatex" -CapabilityName "LaTeX compiler"
Show-WorkflowCapability -CommandName "matlab" -CapabilityName "MATLAB"
if (Test-Path -LiteralPath "Registry::HKEY_CLASSES_ROOT\Visio.Application") {
    Write-Host "Microsoft Visio COM: detected"
}
else {
    Write-Host "Microsoft Visio COM: not detected (required for editable VSDX generation)"
}

if ($CheckOnly) {
    Write-Host "Codex preflight check passed. No Codex configuration was changed."
    exit 0
}

$resolvedRepoRoot = [System.IO.Path]::GetFullPath($repoRoot).TrimEnd("\")
Repair-StaleCodexMarketplaceSource -RepoRoot $resolvedRepoRoot
$marketplaceList = Invoke-CodexCommand -Arguments @("plugin", "marketplace", "list", "--json") |
    ConvertFrom-Json
$existingMarketplace = $marketplaceList.marketplaces |
    Where-Object { $_.name -eq $marketplaceName }

if ($existingMarketplace) {
    $existingRoot = [System.IO.Path]::GetFullPath($existingMarketplace.root).TrimEnd("\")
    if ($existingRoot -ne $resolvedRepoRoot) {
        $installedBeforeMigration = Invoke-CodexCommand -Arguments @(
            "plugin",
            "list",
            "--json"
        ) | ConvertFrom-Json
        foreach ($installedId in @($legacyPluginId, $pluginId)) {
            $matchingPlugin = $installedBeforeMigration.installed |
                Where-Object { $_.pluginId -eq $installedId }
            if ($matchingPlugin) {
                Invoke-CodexCommand -Arguments @("plugin", "remove", $installedId) |
                    Out-Null
            }
        }
        Invoke-CodexCommand -Arguments @(
            "plugin",
            "marketplace",
            "remove",
            $marketplaceName
        ) | Out-Null
        Invoke-CodexCommand -Arguments @(
            "plugin",
            "marketplace",
            "add",
            $resolvedRepoRoot
        ) | Out-Null
        Write-Host "Marketplace path updated: $existingRoot -> $resolvedRepoRoot"
    }
    else {
        Write-Host "Marketplace already registered: $marketplaceName"
    }
}
else {
    Invoke-CodexCommand -Arguments @("plugin", "marketplace", "add", $resolvedRepoRoot) | Out-Null
    Write-Host "Marketplace registered: $marketplaceName"
}

$pluginList = Invoke-CodexCommand -Arguments @("plugin", "list", "--json") | ConvertFrom-Json
$legacyPlugin = $pluginList.installed |
    Where-Object { $_.pluginId -eq $legacyPluginId }
if ($legacyPlugin) {
    Invoke-CodexCommand -Arguments @("plugin", "remove", $legacyPluginId) | Out-Null
    Write-Host "Legacy plugin removed: $legacyPluginId"
    $pluginList = Invoke-CodexCommand -Arguments @("plugin", "list", "--json") |
        ConvertFrom-Json
}
$installedPlugin = $pluginList.installed |
    Where-Object { $_.pluginId -eq $pluginId }
if ($script:marketplaceSourceRepaired -and $installedPlugin) {
    Invoke-CodexCommand -Arguments @("plugin", "remove", $pluginId) | Out-Null
    Invoke-CodexCommand -Arguments @("plugin", "add", $pluginId) | Out-Null
    Write-Host "Plugin source refreshed after marketplace recovery: $pluginId"
}
elseif (-not $installedPlugin) {
    Invoke-CodexCommand -Arguments @("plugin", "add", $pluginId) | Out-Null
    Write-Host "Plugin installed: $pluginId"
}
elseif ($installedPlugin.version -ne $manifest.version -or $installedPlugin.enabled -ne $true) {
    Invoke-CodexCommand -Arguments @("plugin", "remove", $pluginId) | Out-Null
    Invoke-CodexCommand -Arguments @("plugin", "add", $pluginId) | Out-Null
    Write-Host "Plugin updated: $pluginId ($($installedPlugin.version) -> $($manifest.version))"
}
else {
    Write-Host "Plugin already installed and enabled: $pluginId"
}

$verifiedList = Invoke-CodexCommand -Arguments @("plugin", "list", "--json") | ConvertFrom-Json
$verifiedPlugin = $verifiedList.installed |
    Where-Object {
        $_.pluginId -eq $pluginId -and
        $_.version -eq $manifest.version -and
        $_.enabled -eq $true
    }
if (-not $verifiedPlugin) {
    throw "Post-install verification failed for enabled $pluginId version $($manifest.version)."
}

Write-Host "Academic Paper Plugin $($manifest.version) installed in Codex successfully."
Write-Host "Restart Codex or open a new task before using `$paper-intake."
