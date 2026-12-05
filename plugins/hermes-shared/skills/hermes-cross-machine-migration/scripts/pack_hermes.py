#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把当前机器的 Hermes 数据打包成可迁移到另一台机器的目录。

用法:
    python pack_hermes.py [输出目录]
默认输出: 桌面/Hermes迁移-YYYYMMDD（无 Desktop 的 Linux 用 ~/）
"""
import os, shutil, sqlite3, sys, datetime
from pathlib import Path

# ---- 定位 HERMES_HOME ----
def hermes_home() -> Path:
    if os.environ.get("HERMES_HOME"):
        return Path(os.environ["HERMES_HOME"])
    if sys.platform.startswith("win"):
        return Path(os.environ["LOCALAPPDATA"]) / "hermes"
    return Path.home() / ".hermes"

H = hermes_home()
if not H.is_dir():
    sys.exit(f"找不到 Hermes 主目录: {H}\n用环境变量 HERMES_HOME 指定")

today = f"{datetime.date.today():%Y%m%d}"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Desktop" / f"Hermes迁移-{today}"
if not (Path.home() / "Desktop").exists() and len(sys.argv) == 1:
    out = Path.home() / f"Hermes迁移-{today}"
OUT = out
CORE, ATT, DOC = OUT / "core", OUT / "attachments", OUT / "讲义"
DOCS = Path.home() / "Documents"

for sub in (CORE, ATT, DOC):
    if sub.exists():
        shutil.rmtree(sub)
    sub.mkdir(parents=True)

print(f"源 HERMES_HOME: {H}\n输出: {OUT}\n")

# ---- 单文件 ----
for f in ["config.yaml", ".env", "ui-preferences.json", "SOUL.md"]:
    if (H / f).exists():
        shutil.copy2(H / f, CORE / f)
        print(f"[core] {f}")

# ---- 目录（自定义目录按实际需要增删）----
for d in ["memories", "skills", "desktop-plugins", "身份档案"]:
    if (H / d).is_dir():
        shutil.copytree(H / d, CORE / d, dirs_exist_ok=True)
        print(f"[core] {d}/")
for f in ["工作手册-试气组.md"]:          # 任意自定义 md
    if (H / f).exists():
        shutil.copy2(H / f, CORE / f)

# ---- state.db 一致性快照（WAL 运行中也能安全拷）----
src_db, dst_db = H / "state.db", CORE / "state.db"
if src_db.exists():
    for j in ("-wal", "-shm"):
        p = Path(str(dst_db) + j)
        if p.exists():
            p.unlink()
    s = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True)
    d = sqlite3.connect(dst_db)
    s.backup(d)
    d.execute("PRAGMA journal_mode=DELETE")   # 落成单文件
    d.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    d.close(); s.close()
    for j in ("-wal", "-shm"):
        p = Path(str(dst_db) + j)
        if p.exists():
            p.unlink()
    c = sqlite3.connect(f"file:{dst_db}?mode=ro", uri=True)
    ok = c.execute("pragma integrity_check").fetchone()[0]
    n = c.execute("select count(*) from sessions").fetchone()[0]
    m = c.execute("select count(*) from messages").fetchone()[0]
    print(f"[core] state.db 快照 {dst_db.stat().st_size:,} B | {n} 会话 / {m} 消息 | integrity={ok}")

# ---- 附件 ----
if (H / "attachments").is_dir():
    n = 0
    for f in (H / "attachments").iterdir():
        if f.is_file():
            shutil.copy2(f, ATT / f.name)
            n += 1
    print(f"[attachments] {n} 个文件")

# ---- Documents 交付物：前缀白名单，避免误搬整个 Documents ----
PREFIX = ("数理统计", "公式对比")       # 改成当前项目相关前缀
if DOCS.is_dir():
    n = 0
    for f in DOCS.iterdir():
        if f.is_file() and f.name.startswith(PREFIX):
            shutil.copy2(f, DOC / f.name)
            n += 1
    print(f"[讲义] {n} 个文件（前缀 {PREFIX}）")

size = lambda p: sum(x.stat().st_size for x in p.rglob("*") if x.is_file())
print("\n=== 体积 ===")
for p in (CORE, ATT, DOC):
    print(f"{p.name:12s} {size(p)/1048576:8.1f} MB")
print(f"{'合计':12s} {size(OUT)/1048576:8.1f} MB")
print(f"\n完成: {OUT}\n下一步: 整个文件夹拷到 U 盘（不要 zip），到目标机跑 restore_to_target.sh")
