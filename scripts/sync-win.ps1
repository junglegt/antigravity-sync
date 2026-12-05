$ErrorActionPreference = "Stop"

$RepoDir = Split-Path -Parent $PSScriptRoot
$gitProxyArgs = @()

try {
    $reg = Get-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" -ErrorAction Stop
    if ($reg.ProxyEnable -eq 1 -and -not [string]::IsNullOrWhiteSpace($reg.ProxyServer)) {
        $rawProxy = $reg.ProxyServer.Trim()
        $proxyUrl = if ($rawProxy -match "^https?://") { $rawProxy } else { "http://$rawProxy" }
        $gitProxyArgs = @("-c", "http.proxy=$proxyUrl", "-c", "https.proxy=$proxyUrl")
        Write-Output "检测到系统代理，已为本次 Git 临时启用: $proxyUrl"
    }
} catch {
    Write-Output "未检测到系统代理配置，将直接连接。"
}

Write-Output "提示：若连接 GitHub 超时，请先确认已开启 veee VPN。"
Write-Output "正在从远端拉取最新配置..."
& git -C $RepoDir @gitProxyArgs pull --rebase --autostash
if ($LASTEXITCODE -ne 0) {
    throw "git pull 失败，请检查网络/VPN 或解决冲突后重试。"
}

$dirty = & git -C $RepoDir status --porcelain
if (-not [string]::IsNullOrWhiteSpace(($dirty -join ""))) {
    & git -C $RepoDir add -A
    $msg = "sync(win): $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
    & git -C $RepoDir commit -m $msg
    & git -C $RepoDir @gitProxyArgs push
    if ($LASTEXITCODE -ne 0) {
        throw "git push 失败，请检查 GitHub 登录凭证或 VPN 状态。"
    }
    Write-Output "已提交并推送 Windows 端变更。"
} else {
    Write-Output "本地已是最新，无需提交推送。"
}
