#!/bin/sh
# Install the per-login boot reporter LaunchAgent for the current user (no root). Remove: launchctl bootout gui/$(id -u)/org.ryzentosh.boot-report; rm the plist.
set -eu
root="$(cd "$(dirname "$0")/../.." && pwd)"
dst="$HOME/Library/LaunchAgents/org.ryzentosh.boot-report.plist"
sed "s#@ROOT@#$root#g" "$root/tools/launchd/org.ryzentosh.boot-report.plist.in" > "$dst"
plutil -lint "$dst"
launchctl bootout "gui/$(id -u)/org.ryzentosh.boot-report" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$dst"
echo "installed $dst"
