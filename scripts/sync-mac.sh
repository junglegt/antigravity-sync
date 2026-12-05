#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"

echo "正在从远端拉取最新配置..."
git pull --rebase --autostash

if [ -n "$(git status --porcelain)" ]; then
  git add -A
  git commit -m "sync(mac): $(date '+%Y-%m-%d %H:%M')"
  git push
  echo "已提交并推送 Mac 端变更。"
else
  echo "本地已是最新，无需提交推送。"
fi
