$ErrorActionPreference = "Stop"

$RepoDir = Split-Path -Parent $PSScriptRoot
$PluginsDir = Join-Path $env:USERPROFILE ".gemini\config\plugins"

if (-not (Test-Path $PluginsDir)) {
    New-Item -ItemType Directory -Path $PluginsDir -Force | Out-Null
}

foreach ($name in @("chinese-language", "hermes-shared")) {
    $sourceDir = Join-Path $RepoDir "plugins\$name"
    $targetDir = Join-Path $PluginsDir $name

    if (Test-Path -LiteralPath $targetDir) {
        $item = Get-Item -LiteralPath $targetDir -Force
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            [System.IO.Directory]::Delete($targetDir)
        } else {
            $ts = Get-Date -Format "yyyyMMddHHmmss"
            $backupDir = "$targetDir.bak.$ts"
            Write-Output "检测到非链接目录，已重命名备份: $targetDir -> $backupDir"
            Move-Item -LiteralPath $targetDir -Destination $backupDir
        }
    }

    New-Item -ItemType Junction -Path $targetDir -Target $sourceDir | Out-Null
    Write-Output "已挂载: $targetDir -> $sourceDir"
}

Write-Output "--- 当前 Windows 插件目录 ---"
Get-ChildItem -LiteralPath $PluginsDir -Force | Select-Object Name, Attributes, Target
