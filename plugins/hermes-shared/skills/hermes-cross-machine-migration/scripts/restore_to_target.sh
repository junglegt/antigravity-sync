#!/bin/bash
# 在目标机（macOS/Linux）恢复 Hermes 数据。
# 用法: cp 到桌面后 -> chmod +x restore_to_target.sh && bash restore_to_target.sh
set -e
cd "$(dirname "$0")"
SRC="$(pwd)"
HH="${HERMES_HOME:-$HOME/.hermes}"
STAMP=$(date +%Y%m%d_%H%M%S)

echo "源: $SRC"
echo "目标: $HH"

if [ ! -d "$HH" ]; then
  echo "✗ 未找到 $HH"
  echo "  请先安装 Hermes 并至少启动一次（装的时候要能访问 GitHub）："
  echo "    curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash"
  echo "    hermes doctor && hermes   # 进去后 /exit"
  read -p "装好后按回车继续（Ctrl+C 放弃）..."
fi
mkdir -p "$HH"

# 备份目标机已有文件
for f in config.yaml .env state.db ui-preferences.json; do
  [ -e "$HH/$f" ] && cp -p "$HH/$f" "$HH/$f.bak.$STAMP"
done
for d in memories skills 身份档案 desktop-plugins; do
  [ -d "$HH/$d" ] && mv "$HH/$d" "$HH/$d.bak.$STAMP"
done
echo "已备份原有文件（后缀 .bak.$STAMP）"

cp -Rf "$SRC/core/." "$HH/"          # core/. 才能带上 .env 隐菏文件
chmod 600 "$HH/.env" 2>/dev/null || true
echo "✓ 配置 / 记忆 / 技能 / 会话历史 已恢复"

mkdir -p "$HH/attachments"
cp -Rf "$SRC/attachments/." "$HH/attachments/" 2>/dev/null || true
mkdir -p "$HOME/Documents"
[ -d "$SRC/讲义" ] && cp -Rf "$SRC/讲义/." "$HOME/Documents/"
echo "✓ 附件与讲义已恢复（讲义 → ~/Documents）"

echo
echo "完成。接着执行："
echo "  hermes doctor        # 检查模型与密钥"
echo "  hermes               # 或打开桌面端 App，确认会话列表/记忆/语言人格正常"
read -p "按回车关闭..."
