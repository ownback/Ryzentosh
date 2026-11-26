#!/bin/sh
# Recreate the shared symlinks inside a project repo (symlinks to the control plane don't survive a GitHub clone).
# Usage: tools/link-shared.sh <path-to-Ryzentosh-X>   (or run without args from inside the project repo)
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
P="$(cd "${1:-.}" && pwd)"
case "$P" in "$ROOT"/Ryzentosh-*) ;; *) echo "link-shared: $P is not under $ROOT/Ryzentosh-*" >&2; exit 1;; esac
mkdir -p "$P/.agents/skills" "$P/.claude/skills"
ln -sfn ../../../.agents/skills/ryzentosh "$P/.agents/skills/ryzentosh"
ln -sfn ../../../.agents/skills/ryzentosh "$P/.claude/skills/ryzentosh"
ln -sfn ../../.claude/agents "$P/.claude/agents"
# settings.json is a real file in each project (copied, so a project may add its own permissions); hooks point at $HOME/Projects/Ryzentosh.
[ -f "$P/.claude/settings.json" ] || cp "$ROOT/.claude/settings.json" "$P/.claude/settings.json"
echo "linked: $P"
