#!/usr/bin/env bash
# sync-plugins.sh — dsh-plugin 同步入口（编排逻辑全部在 scripts/sync_all.py）
# 用法: ./scripts/sync-plugins.sh [--push] [--verify] [--notify] [GITHUB_TOKEN]
#   --push    提交并推送 main（含镜像重试阶梯 + 远端 head 核对）
#   --verify  核对远端 head 与 Pages 部署 run
#   --notify  飞书通知同步结果
#   无 flag 时只抓取+生成，不提交不推送。末行输出 JSON 摘要。

set -uo pipefail

DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR"

TOKEN=""
ARGS=()
for a in "$@"; do
  case "$a" in
    --push|--verify|--notify) ARGS+=("$a") ;;
    *) TOKEN="$a" ;;
  esac
done

if [ -z "$TOKEN" ]; then TOKEN="${GITHUB_TOKEN:-}"; fi
if [ -z "$TOKEN" ] && [ -f /root/.config/env/github.sh ]; then
  source /root/.config/env/github.sh >/dev/null 2>&1 || true
  TOKEN="${GITHUB_TOKEN:-}"
fi
if [ -z "$TOKEN" ]; then
  echo "Error: GITHUB_TOKEN required (source /root/.config/env/github.sh or pass as arg)"
  exit 1
fi

exec python3 -u scripts/sync_all.py --token "$TOKEN" ${ARGS[@]+"${ARGS[@]}"}
