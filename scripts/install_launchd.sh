#!/usr/bin/env bash
# launchd plist 설치/제거 헬퍼.
#   ./scripts/install_launchd.sh install
#   ./scripts/install_launchd.sh uninstall
#   ./scripts/install_launchd.sh status
#   ./scripts/install_launchd.sh test    # 즉시 1회 실행 (디버깅)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LABEL="com.khunter.daily"
TEMPLATE="$REPO_ROOT/deploy/$LABEL.plist"
TARGET_DIR="$HOME/Library/LaunchAgents"
TARGET="$TARGET_DIR/$LABEL.plist"

cmd="${1:-status}"

case "$cmd" in
install)
    if [[ ! -f "$TEMPLATE" ]]; then
        echo "ERROR: template not found: $TEMPLATE" >&2
        exit 1
    fi
    mkdir -p "$TARGET_DIR"
    sed -e "s|{{REPO_ROOT}}|$REPO_ROOT|g" \
        -e "s|{{USER}}|$USER|g" \
        "$TEMPLATE" > "$TARGET"
    # 기존 항목 있으면 unload 후 load
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    launchctl bootstrap "gui/$(id -u)" "$TARGET"
    launchctl enable "gui/$(id -u)/$LABEL"
    echo "✓ installed: $TARGET"
    echo "  next 09:00 KST에 자동 실행됩니다. 'status'로 확인하세요."
    ;;
uninstall)
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$TARGET"
    echo "✓ uninstalled"
    ;;
status)
    if [[ -f "$TARGET" ]]; then
        echo "plist: $TARGET (installed)"
    else
        echo "plist: not installed"
    fi
    launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null | head -20 || echo "(not loaded)"
    ;;
test)
    launchctl kickstart -k "gui/$(id -u)/$LABEL"
    echo "✓ kickstarted — 로그: $REPO_ROOT/data/logs/launchd.{out,err}"
    ;;
*)
    echo "Usage: $0 {install|uninstall|status|test}" >&2
    exit 2
    ;;
esac
