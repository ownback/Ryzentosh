#!/bin/sh
# Recreate the shared symlinks (skill + subagents) inside a Ryzentosh-<X> checkout or worktree.
# In a control-plane checkout or worktree it is a no-op success (the skill and agents are tracked there).
# Works wherever the checkout lives (e.g. T3 worktrees under ~/Projects/worktrees/...): the link target is
# computed relative to the control plane. In worktrees, the rewritten links are marked skip-worktree so they
# don't show up as changes. T3 runs this on every new worktree (project script "link-shared").
# Usage: link-shared.sh [<path>]   (default: current directory)
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
P="$(cd "${1:-.}" && git rev-parse --show-toplevel)"
url="$(git -C "$P" remote get-url origin 2>/dev/null || true)"
case "$P:$url" in
  "$ROOT"/Ryzentosh-*:*|*:*ownback/Ryzentosh-*) ;;
  *:*ownback/Ryzentosh|*:*ownback/Ryzentosh.git|*:*ownback/Ryzentosh/)
    # Control-plane checkout or worktree: the skill and agents are tracked files here, nothing to link.
    echo "link-shared: $P is a control-plane checkout; skill and agents are tracked here (nothing to link)"; exit 0;;
  *) echo "link-shared: $P is not a Ryzentosh-<X> checkout" >&2; exit 1;;
esac
rel() { /usr/bin/python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$1" "$2"; }
mkdir -p "$P/.agents/skills" "$P/.claude/skills"
ln -sfn "$(rel "$ROOT/.agents/skills/ryzentosh" "$P/.agents/skills")" "$P/.agents/skills/ryzentosh"
ln -sfn "$(rel "$ROOT/.agents/skills/ryzentosh" "$P/.claude/skills")" "$P/.claude/skills/ryzentosh"
ln -sfn "$(rel "$ROOT/.claude/agents" "$P/.claude")" "$P/.claude/agents"
# Copies settings.json only when the checkout has none; components track their own .claude/settings.json.
[ -f "$P/.claude/settings.json" ] || cp "$ROOT/.claude/settings.json" "$P/.claude/settings.json"
if [ "$(git -C "$P" rev-parse --git-dir)" != "$(git -C "$P" rev-parse --git-common-dir)" ]; then
  git -C "$P" update-index --skip-worktree .agents/skills/ryzentosh .claude/skills/ryzentosh .claude/agents 2>/dev/null || true
fi
echo "linked: $P"
