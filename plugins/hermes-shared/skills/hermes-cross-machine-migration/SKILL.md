---
name: hermes-cross-machine-migration
description: "Use when 跨机迁移或同步 Hermes 数据（只搬数据不搬程序）"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, macos, linux]
metadata:
  hermes:
    tags: [hermes, migration, backup, sync, cross-platform, state.db, hermes-home]
    related_skills: [hermes-agent]
---

# Hermes 跨机迁移与双端同步

在一台机器上复习/工作到一半，要换到另一台（Windows ↔ macOS/Linux）继续，要求"无缝衔接"。

**核心原则：程序不搬，只搬数据。** Hermes 本体按平台装（Windows 有安装器、mac 用 install.sh），数据全在 `HERMES_HOME` 里，可整体搬。

## When to Use

- 用户说"换电脑继续用 Hermes""从单位电脑搬到家里""两台电脑无缝衔接""备份/恢复 Hermes"
- 需要把会话历史、记忆、技能、自定义人格与服务端配置整体搬家
- 双端来回切换后进度不一致，需要搞清到底该同步哪几个文件

不适用：同机重装（直接备份 `HERMES_HOME` 即可，不必做跨平台兼容处理）。

## 1. 先定位 HERMES_HOME（两平台不同）

| 平台 | 默认路径 |
|---|---|
| Windows | `%LOCALAPPDATA%\hermes`（**不是** `~/.hermes`） |
| macOS / Linux | `~/.hermes` |

用 `hermes --version` 会打印 `Install directory`，或读 `$HERMES_HOME`。profile 在 `HERMES_HOME/profiles/<name>/`，搬的是**正在用的那个**。

## 2. 打包清单

必需：
- `config.yaml`（模型、`display.language`、`personality` 全在此，别漏）
- `.env`（API 密钥 —— **敏感**）
- `state.db`（会话历史，**必须做一致性快照**，见 §3）
- `memories/`（MEMORY.md / USER.md）
- `skills/`（含自建技能）
- 自定义目录（如 `身份档案/`、`工作手册-*.md`）、`desktop-plugins/`、`ui-preferences.json`、`SOUL.md`
- 用户资料：`attachments/`（教材 PDF、上传件）+ `~/Documents` 里生成的交付物（讲义等）

不拷：程序本体、venv、`cron/`（目标机重建）、`weixin/`（重新扫码）、`cache/`（可几百 MB）。

## 3. state.db 一致性快照（关键，别直接 cp）

数据库是 WAL 模式且 gateway 正在写，直接复制 `state.db` 会漏掉 `-wal` 里的最新提交，甚至拷出损坏库。用 sqlite backup API：

```python
import sqlite3
src = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True)
dst = sqlite3.connect(dst_db)
src.backup(dst)                 # 在线一致性快照，无需停 Hermes
dst.execute("PRAGMA journal_mode=DELETE")   # 落成单文件，避免 -wal/-shm
dst.execute("PRAGMA wal_checkpoint(TRUNCATE)")
dst.close(); src.close()
# 再删除 state.db-wal / state.db-shm，否则带到目标机会干扰数据库
```

打包后必须验证：`pragma integrity_check` = ok，并数 `sessions`/`messages` 行数。

## 4. 传输方式与两个格式坑

- **U 盘 / 移动硬盘（exFAT）最稳**，直接拷文件夹，不要压缩。
- ❌ 不要用 Windows 生成的 zip：macOS 解压后中文文件名乱码。要压缩用 `tar czf`。
- ⚠️ **exFAT/FAT32 不保存 Unix 权限**：`.command`/`.sh` 到 Mac 后没有执行位，必须 `chmod +x` 后用 `bash 脚本` 运行，Finder 双击会报错。再补 `xattr -d com.apple.quarantine` 免"无法验证开发者"。
- ⚠️ **Windows 的 git-bash 里不要用 robocopy 拷含中文的路径**：MSYS 传参是 UTF-8，cmd 按 GBK 解释，`robocopy` 静默失败（目标目录根本不创建、退出码仍是 0）。改用 `cp -r "源" 目标/`，或给 robocopy 传纯 ASCII 短名。
- 局域网直传：Mac 开「文件共享」→ Windows 访问 `\\MacIP`。教学/办公网段常互相隔离，不通就回退 U 盘。

## 5. 目标机恢复顺序

1. 先装 Hermes 并**至少启动一次**（`hermes doctor` + `hermes` 进一次退出），让它建好 `HERMES_HOME`。装 Hermes 要连 GitHub，国内需先开代理/VPN。
2. 备份目标机已有文件（`*.bak.时间戳`），再 `cp -Rf core/. $HERMES_HOME/`（`core/.` 才能带上 `.env` 这类隐藏文件）。
3. `chmod 600 $HERMES_HOME/.env`。
4. 把附件放 `$HERMES_HOME/attachments/`（名字保持一致），用户资料放 `~/Documents`。
5. 装目标平台办公软件（如 WPS for Mac）保持交付物一致。

## 6. 验收清单

- [ ] `hermes doctor` 无红错，模型正确
- [ ] 会话列表能看到历史会话（`state.db` 生效）
- [ ] 问一个只有记忆里才有的事实（考纲/偏好/项目细节），答对 → `memories/` 生效
- [ ] 界面语言、人格与源机一致 → `config.yaml` 生效
- [ ] 能打开 `attachments/` 里的大 PDF/讲义

## 7. 双端同步铁律

数据是**单机文件**，不存在自动同步：

- 同步三样：`state.db` + `memories/` + `~/Documents` 新交付物。
- **离开哪台机器前先导出，到另一台先关掉 Hermes 再覆盖。**
- **绝不允许两端同时运行又互拷 `state.db`**：后覆盖者直接丢掉前者的会话。
- 旧会话记录的 `cwd` 是源机绝对路径（如 `C:\Users\win`），跨平台后恢复该会话时终端工具可能报"目录不存在"——不影响使用，新建会话继续即可（记忆/技能/资料都在）。
- `.env` 含密钥：U 盘传完、目标机恢复完，删掉 U 盘上的副本；该盘别外借。

## 8. 需要在对端机器上动手（不是搬数据）

用户说"帮我远程调试另一台机器上的 Hermes"（起不来、连不上模型、工具报错），不要在迁移流程里硬套：
走 SSH 免密通道 + `hermes doctor/status/dump/debug share` 诊断阶梯：加载 `hermes-agent` 技能后
`skill_view(name='hermes-agent', file_path='references/remote-debugging.md')`（含局域网定位对端、Intel Mac 平台边界、网络与中文控制输出的坑）。
两台机器互通数据是 §1-§7；让对端的 agent 干活是另一类任务。

## 脚本

- `scripts/pack_hermes.py` —— 源机（Windows/mac/Linux）生成迁移包，含 state.db 快照与体积汇总
- `scripts/restore_to_target.sh` —— 目标机（macOS/Linux）一键恢复，自动备份原文件

## 已验证案例

Windows 11 台式机 → macOS 笔记本，418 MB / 464 文件：快照 22 会话 / 2466 消息 `integrity_check=ok`，7 个关键文件 MD5 与源一致，目标机恢复后记忆、技能、会话、教材 PDF 全部可用。
