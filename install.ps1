param(
    [ValidateSet("antigravity", "claude", "codex", "all")]
    [string]$Target = $(if ($env:APPLY_ANYWHERE_TARGET) { $env:APPLY_ANYWHERE_TARGET } else { "all" })
)

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/rawenergon/apply-anywhere.git"
$ScriptPath = $MyInvocation.MyCommand.Path
$CleanupTemp = $false

if ($ScriptPath -and (Test-Path (Join-Path (Split-Path -Parent $ScriptPath) "plugin.json"))) {
    $Source = Split-Path -Parent $ScriptPath
} else {
    $Source = Join-Path ([System.IO.Path]::GetTempPath()) ("apply-anywhere-" + [System.Guid]::NewGuid().ToString("N").Substring(0, 8))
    git clone --depth 1 $RepoUrl $Source
    $CleanupTemp = $true
}

function Install-PluginDir([string]$Dest) {
    New-Item -ItemType Directory -Force -Path $Dest | Out-Null
    Copy-Item -Path "$Source\*" -Destination $Dest -Recurse -Force -Exclude ".git", ".apply-anywhere", "runs", "__pycache__", ".pytest_cache", "build", "dist", "*.egg-info", ".venv", "venv"
    foreach ($dotDir in @(".claude-plugin", ".codex-plugin")) {
        $srcDot = Join-Path $Source $dotDir
        if (Test-Path $srcDot) {
            Copy-Item -Path $srcDot -Destination (Join-Path $Dest $dotDir) -Recurse -Force
        }
    }
    Get-ChildItem -Path $Dest -Include "__pycache__", ".pytest_cache", "build", "dist", "*.egg-info" -Recurse -Force -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "Installed Apply Anywhere -> $Dest"
}

try {
    if ($Target -in @("antigravity", "all")) {
        Install-PluginDir (Join-Path $env:USERPROFILE ".gemini\config\plugins\apply-anywhere")
    }
    if ($Target -in @("claude", "all")) {
        Install-PluginDir (Join-Path $env:USERPROFILE ".claude\plugins\apply-anywhere")
    }
    if ($Target -in @("codex", "all")) {
        $CodexSkills = Join-Path $env:USERPROFILE ".codex\skills"
        New-Item -ItemType Directory -Force -Path $CodexSkills | Out-Null
        Get-ChildItem "$Source\skills" -Directory | ForEach-Object {
            $skillName = if ($_.Name -eq "apply-run") { "apply-run" } else { "apply-" + $_.Name }
            $destSkill = Join-Path $CodexSkills $skillName
            New-Item -ItemType Directory -Force -Path $destSkill | Out-Null
            Copy-Item -Path "$($_.FullName)\*" -Destination $destSkill -Recurse -Force
        }
        Install-PluginDir (Join-Path $env:USERPROFILE ".codex\plugins\apply-anywhere")
    }

    if (Get-Command python -ErrorAction SilentlyContinue) {
        python -m pip install --upgrade --quiet "$Source"
        Write-Host "Installed apply-anywhere CLI via pip."
    }
} finally {
    if ($CleanupTemp -and (Test-Path $Source)) {
        Remove-Item -Path $Source -Recurse -Force -ErrorAction SilentlyContinue
    }
}
