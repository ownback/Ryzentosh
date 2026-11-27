#!/bin/sh
# Ryzentosh workstation bootstrap / health check. Idempotent.
#   tools/bootstrap.sh              # check everything, install missing base ports (asks for sudo)
#   tools/bootstrap.sh --check      # check only, install nothing
#   tools/bootstrap.sh --with mesa  # also install the "mesa" port group
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OPT="$HOME/.local/opt"
CHECK=0; PORT_GROUPS="base"
while [ $# -gt 0 ]; do case "$1" in --check) CHECK=1;; --with) shift; PORT_GROUPS="$PORT_GROUPS $1";; esac; shift; done
ok() { printf '  ok   %s\n' "$1"; }; bad() { printf '  MISS %s\n' "$1"; MISSING=1; }
MISSING=0
echo "== System"
sw_vers -buildVersion | grep -q 25G241 && ok "macOS 25G241 (pinned)" || bad "macOS build is $(sw_vers -buildVersion), pinned is 25G241"
xcodebuild -version >/dev/null 2>&1 && ok "$(xcodebuild -version | head -1)" || bad "Xcode"
xcrun -f clangd >/dev/null 2>&1 && ok "clangd" || bad "clangd (Xcode toolchain)"
[ -d /Library/Developer/KDKs ] && ls /Library/Developer/KDKs | grep -q 25G241 && ok "KDK 25G241" || bad "KDK 25G241 (owner: download from developer.apple.com/download/all, search 'Kernel Debug Kit 26.7.1')"
command -v port >/dev/null && ok "MacPorts $(port version | awk '{print $2}')" || bad "MacPorts"
echo "== Agent tooling"
[ -x "$OPT/codebase-memory-mcp/codebase-memory-mcp" ] && ok "codebase-memory-mcp $("$OPT/codebase-memory-mcp/codebase-memory-mcp" --version 2>/dev/null)" || bad "codebase-memory-mcp ($OPT/codebase-memory-mcp)"
[ -x "$OPT/ghidra_12.2_PUBLIC/support/analyzeHeadless" ] && ok "Ghidra 12.2" || bad "Ghidra 12.2 ($OPT/ghidra_12.2_PUBLIC)"
ls -d "$OPT"/jdk-25*/Contents/Home >/dev/null 2>&1 && ok "JDK 25 (Ghidra)" || bad "JDK 25 ($OPT/jdk-25*)"
[ -x "$OPT/rea/node_modules/.bin/rea" ] && ok "REA $(/opt/local/bin/node "$OPT/rea/node_modules/.bin/rea" --version 2>/dev/null)" || bad "REA ($OPT/rea)"
command -v gh >/dev/null && gh auth status >/dev/null 2>&1 && ok "gh authenticated" || bad "gh auth"
[ -x "$ROOT/tools/bin/ocvalidate" ] && ok "ocvalidate (OpenCore 1.0.8)" || bad "tools/bin/ocvalidate (unzip Utilities/ocvalidate from OpenCore-1.0.8-RELEASE.zip)"
echo "== Ports"
want=$(awk -v groups="$PORT_GROUPS" 'BEGIN{g="base"; split(groups,a," "); for(i in a) on[a[i]]=1}
  /^group:/{g=$2; next} /^#/||NF==0{next} { if (on[g]) print $1 }' "$ROOT/tools/ports.txt")
need=""
for p in $want; do port -q installed "$p" 2>/dev/null | grep -q active && ok "$p" || { bad "$p"; need="$need $p"; }; done
if [ -n "$need" ] && [ $CHECK -eq 0 ]; then echo "installing:$need"; sudo port -N install $need; fi
echo "== Repos"
for r in "$ROOT"/Ryzentosh-*; do [ -d "$r/.git" ] && "$ROOT/tools/link-shared.sh" "$r" >/dev/null && ok "$(basename "$r") linked"; done
echo "== Hook tests"
/usr/bin/python3 "$ROOT/tests/hooks/test_guards.py" | grep -q "failures: 0" && ok "guard tests pass" || bad "guard tests"
[ $MISSING -eq 0 ] && echo "bootstrap: all good" || echo "bootstrap: see MISS lines above"
