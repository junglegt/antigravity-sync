# Antigravity 跨平台配置同步仓库

本仓库用于在 **Windows（宿舍台式机）** 与 **macOS（办公室 Mac）** 之间同步 Antigravity 的通用插件、规则与 Skills。

## 一、同步范围说明

### 1. 纳入同步的内容（本仓库 `plugins/`）
- `plugins/chinese-language/`：全局简体中文交流规则（`AGENTS.md`）。
- `plugins/hermes-shared/`：
  - 通用规则：`hermes-profile.md`（郭工工作定位与行为准则，Windows 默认归档 `D:\Antigravity产出归档`，macOS 默认归档 `~/AI-Agents/04-Antigravity`）、`hermes-student-profile.md`（学习与讲题模式）。
  - 19 个跨平台通用 Skills：`arxiv`、`audit-response-statement`、`blocked-page-recovery`、`chemical-material-procurement-summary`、`docx`、`fracturing-monitoring-review`、`hermes-cross-machine-migration`、`home-av-selection`、`home-wifi-mesh-planning`、`local-agent-inventory`、`local-knowledge-base-prep`、`obsidian`、`overseas-account-verification`、`pdf`、`powerpoint`、`purchase-advisory`、`textbook-exercise-solutions`、`thesis-progress-deck`、`xlsx`。

### 2. 不纳入本仓库的内容
- **Windows 本机专属插件**（留在 Windows `~/.gemini/config/plugins/hermes-win-local/`）：`hermes-environment.md` 与 5 个 Windows 专属 Skills（`antigravity-chinese-ui`、`windows-disk-cleanup`、`windows-network-proxy-dns`、`windows-software-install`、`wps-office`）。
- **macOS 本机专属插件**（留在 Mac `~/.gemini/config/plugins/hermes-mac-local/`）：`hermes-memory.md` 与 8 个 Mac/虚拟机专属 Skills（`macos-dual-exit-routing`、`ios-device-backup`、`macos-windows-vm`、`macos-app-install-troubleshooting`、`macos-remote-hermes-debug`、`macos-touchbar-and-now-playing`、`macos-network-diagnostics`、`wps-office`）。
- **大体积第三方插件**（`ppt-master`，约 74 MB）：直接从上游公开仓库克隆，Mac 首次运行 `scripts/setup-mac.sh` 时会自动克隆。
- **单机状态与历史对话**：`config.json`、登录态、缓存、SQLite 历史对话数据库等不跨系统同步。

---

## 二、首次使用步骤

### 第 1 步：在 Windows 关联 GitHub 私有仓库并首次推送
1. 开启 `veee VPN`，在 GitHub 新建一个 **Private（私有）** 仓库（例如 `antigravity-sync`，不要勾选自动创建 README）。
2. 在 Windows PowerShell 中执行（将 `<你的用户名>` 替换为实际 GitHub 用户名）：

```powershell
cd C:\Users\win\.gemini\antigravity-sync
git remote add origin https://github.com/junglegt/antigravity-sync.git
git -c http.proxy=http://127.0.0.1:15236 -c https.proxy=http://127.0.0.1:15236 push -u origin main
```

### 第 2 步：在 Mac 上克隆并一键挂载
在 Mac 终端执行以下两条命令（若当前未设好 GitHub 代理可先开启代理）：

```bash
git clone https://github.com/junglegt/antigravity-sync.git ~/.gemini/antigravity-sync
bash ~/.gemini/antigravity-sync/scripts/setup-mac.sh
```

执行完成后，重启 Mac 上的 Antigravity 即可看到已生效的规则与 Skills。

---

## 三、日常双向同步

修改了任意通用规则或 Skill 后，在当前电脑运行对应同步脚本即可（换另一台电脑开机后也先运行一次同步）：

- **Windows**：
  ```powershell
  powershell -ExecutionPolicy Bypass -File C:\Users\win\.gemini\antigravity-sync\scripts\sync-win.ps1
  ```
- **macOS**：
  ```bash
  bash ~/.gemini/antigravity-sync/scripts/sync-mac.sh
  ```
