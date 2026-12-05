#!/usr/bin/env bash
# 本机 AI 智能体只读盘点探针。不修改、不移动任何文件。
#
# 用法:
#   bash inventory-probe.sh             # 快速：命令入口 / 版本 / 数据目录 / 进程
#   bash inventory-probe.sh --size      # 附加占用（大目录慢，~/.hermes 常 7G+）
#   bash inventory-probe.sh --sessions  # 附加会话数量
#   bash inventory-probe.sh --size --sessions
set -u

WANT_SIZE=0; WANT_SESS=0
for a in "$@"; do
  case "$a" in
    --size) WANT_SIZE=1 ;;
    --sessions) WANT_SESS=1 ;;
    *) echo "unknown flag: $a" >&2; exit 2 ;;
  esac
done

line() { printf '%s\n' "----------------------------------------------------------------------------"; }
has()  { command -v "$1" >/dev/null 2>&1; }

probe_cli() {  # <name> [version args...]  —— 不在 PATH 中就显示 "-"，不报错
  local name="$1"; shift
  if ! has "$name"; then printf ' %-12s %s\n' "$name" "-"; return; fi
  local bin v
  bin=$(command -v "$name")
  v=$("$bin" "$@" 2>/dev/null | head -1 | tr -d '\r')
  [ -z "$v" ] && v='(no output)'
  printf ' %-12s %-50s %s\n' "$name" "$bin" "$v"
}

line; printf ' 1) Agent commands on PATH\n'; line
printf ' %-12s %-50s %s\n' AGENT ENTRY VERSION
for n in hermes hermes-acp claude codex opencode gemini qwen aider goose amp crush cursor-agent; do
  probe_cli "$n" --version
done
printf ' note: `command -v continue` hits a zsh keyword, not the Continue extension - do not list it.\n'

line; printf ' 2) Global package installs\n'; line
if has npm; then npm ls -g --depth=0 2>/dev/null | sed 's/^/ /'; fi
if has brew; then brew list --formula 2>/dev/null | tr '\n' ' ' | sed 's/^/ brew: /'; echo; fi
if has ollama; then ollama list 2>/dev/null | sed 's/^/ ollama: /'; fi
if has docker; then docker ps -a --format '{{.Names}}\t{{.Image}}' 2>/dev/null | sed 's/^/ docker: /'; fi

line; printf ' 3) GUI apps (macOS)\n'; line
for d in /Applications "$HOME/Applications"; do
  [ -d "$d" ] || continue
  for app in "$d"/*.app; do
    [ -e "$app" ] || continue
    base=$(basename "$app")
    case "$base" in
      *Cursor*|*Windsurf*|*Claude*|*ChatGPT*|*Copilot*|*Zed*|*Trae*|*Qoder*|*Kimi*|*Doubao*|*Comate*|*CodeBuddy*|*Hermes*|*DeepSeek*|*Ollama*|*LM*Studio*)
        plist="$app/Contents/Info.plist"
        ver=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$plist" 2>/dev/null || echo '-')
        bid=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$plist" 2>/dev/null || echo '-')
        printf ' %-40s v%-12s %s\n' "$base" "$ver" "$bid"
        ;;
    esac
  done
done

line; printf ' 4) Data / config dirs\n'; line
printf ' %-22s %-8s %s\n' DIR EXISTS SIZE
for p in "$HOME/.hermes" "$HOME/.claude" "$HOME/.codex" "$HOME/.gemini" "$HOME/.dsh" \
         "$HOME/.openclaw" "$HOME/.cursor" "$HOME/.ollama"; do
  if [ -e "$p" ]; then
    size='-'
    if [ "$WANT_SIZE" = 1 ]; then size=$(du -sh "$p" 2>/dev/null | awk '{print $1}'); fi
    printf ' %-22s %-8s %s\n' "$(basename "$p")" yes "$size"
  else
    printf ' %-22s %-8s %s\n' "$(basename "$p")" no -
  fi
done

if [ "$WANT_SESS" = 1 ]; then
  line; printf ' 5) Session counts\n'; line
  if has sqlite3 && [ -f "$HOME/.hermes/state.db" ]; then
    printf ' Hermes (state.db sessions): %s\n' \
      "$(sqlite3 "$HOME/.hermes/state.db" 'select count(*) from sessions where archived=0;' 2>/dev/null || echo '?')"
  fi
  printf ' Claude Code (*.jsonl):     %s\n' "$(find "$HOME/.claude/projects" -name '*.jsonl' 2>/dev/null | wc -l | tr -d ' ')"
  printf ' DeepSeek Harness (zstd):   %s\n' "$(find "$HOME/.dsh/sessions" -name 'session.v4.jsonl.zstd' 2>/dev/null | wc -l | tr -d ' ')"
fi

line; printf ' 6) Running processes\n'; line
found=0
for pat in "/Applications/Hermes.app/Contents/MacOS/Hermes" \
           "/Applications/DeepSeek Harness.app/Contents/MacOS/DeepSeek Harness" \
           "claude-code"; do
  if pgrep -f "$pat" >/dev/null 2>&1; then echo " running: $pat"; found=1; fi
done
[ "$found" = 0 ] && echo " none of the known agents are running"
line
