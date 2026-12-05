#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PLUGINS_DIR="$HOME/.gemini/config/plugins"

mkdir -p "$PLUGINS_DIR"

for name in chinese-language hermes-shared; do
  source_dir="$REPO_DIR/plugins/$name"
  target_dir="$PLUGINS_DIR/$name"

  if [ -e "$target_dir" ] && [ ! -L "$target_dir" ]; then
    backup_dir="${target_dir}.bak.$(date +%Y%m%d%H%M%S)"
    echo "检测到非软链接目录，先备份: $target_dir -> $backup_dir"
    mv "$target_dir" "$backup_dir"
  fi

  ln -sfn "$source_dir" "$target_dir"
  echo "已挂载: $target_dir -> $source_dir"
done

if [ ! -e "$PLUGINS_DIR/ppt-master" ]; then
  echo "正在克隆 ppt-master 插件..."
  if ! git clone --depth 1 https://github.com/hugohe3/ppt-master.git "$PLUGINS_DIR/ppt-master"; then
    echo "[警告] 克隆 ppt-master 失败，请检查网络或代理后手动运行："
    echo "  git clone --depth 1 https://github.com/hugohe3/ppt-master.git \"$PLUGINS_DIR/ppt-master\""
  fi
else
  echo "已存在 ppt-master，跳过克隆。"
fi

echo "--- 当前 Mac 插件目录 ---"
ls -la "$PLUGINS_DIR"
