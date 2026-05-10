#!/usr/bin/env bash
# 매일 자동 실행 래퍼. launchd가 호출. 실패 시 macOS notification.
# Usage: ./scripts/run_daily.sh
set -uo pipefail

# 저장소 루트로 이동
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT" || exit 1

# uv 경로 보장
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

LOG_DIR="$REPO_ROOT/data/logs"
mkdir -p "$LOG_DIR"
DAILY_LOG="$LOG_DIR/launchd.out"
ERROR_LOG="$LOG_DIR/launchd.err"

ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
echo "[$ts] starting run_daily.sh from $REPO_ROOT" >> "$DAILY_LOG"

if ! command -v uv >/dev/null 2>&1; then
    echo "[$ts] FATAL: uv not on PATH ($PATH)" >> "$ERROR_LOG"
    exit 127
fi

# 실제 수집
if uv run python scripts/collect_daily.py >> "$DAILY_LOG" 2>> "$ERROR_LOG"; then
    ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
    echo "[$ts] OK" >> "$DAILY_LOG"
    exit 0
fi

ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
echo "[$ts] FAIL exit_code=$?" >> "$ERROR_LOG"
exit 1
