#!/usr/bin/python3
"""PreToolUse(Bash): before `git commit` / `git push`, scan what would be published for identity data.

Literal patterns come from .private/private-patterns.txt (one per line, '#' comments). Regexes catch common
identity keys and MAC addresses. The message never echoes the secret itself.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from ryz_common import PRIVATE, block, git, read_input  # noqa: E402

data = read_input()
if data.get("tool_name") != "Bash":
    sys.exit(0)
cmd = (data.get("tool_input") or {}).get("command", "")
cwd = data.get("cwd") or os.getcwd()
is_commit = re.search(r"\bgit\b[^;&|]*\bcommit\b", cmd)
is_push = re.search(r"\bgit\b[^;&|]*\bpush\b|\bgh\s+(repo\s+create|release\s+create)\b", cmd)
if not (is_commit or is_push):
    sys.exit(0)

# Which repo? Honour `git -C <dir>` and `cd <dir> &&`.
m = re.search(r"git\s+-C\s+(\"[^\"]+\"|'[^']+'|\S+)", cmd) or re.search(r"\bcd\s+(\"[^\"]+\"|'[^']+'|\S+)", cmd)
if m:
    cand = os.path.expanduser(m.group(1).strip("\"'"))
    cwd = cand if os.path.isabs(cand) else os.path.join(cwd, cand)

if is_commit:
    if re.search(r"\bcommit\b[^;&|]*\s-(a|am|[a-z]*a[a-z]*)\b", cmd):
        diff = git(["diff", "HEAD", "--unified=0", "--no-color"], cwd)
    else:
        diff = git(["diff", "--cached", "--unified=0", "--no-color"], cwd)
else:
    upstream = git(["rev-parse", "--abbrev-ref", "@{upstream}"], cwd).strip()
    rng = (upstream + "..HEAD") if upstream else "HEAD"
    diff = git(["log", "-p", "--no-color", "--unified=0", rng], cwd) if upstream else git(["show", "--no-color", "--unified=0", "HEAD"], cwd)
    diff += git(["ls-files", "-z"], cwd).replace("\0", "\n") if not upstream else ""

added = "\n".join(l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++"))
if not added and not is_push:
    sys.exit(0)
text = added if added else diff

hits = []
pat_file = PRIVATE / "private-patterns.txt"
if pat_file.exists():
    for i, line in enumerate(pat_file.read_text().splitlines()):
        s = line.strip()
        if s and not s.startswith("#") and len(s) >= 6 and s in text:
            hits.append("private pattern #%d" % i)

REGEXES = {
    "SMBIOS key with value": r"<key>(SystemSerialNumber|MLB|SystemUUID|ROM|BoardSerialNumber)</key>\s*<(string|data)>(?!\s*(XXXX|PLACEHOLDER|<|0{6}))[^<]{4,}<",
    "MAC address": r"\b(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}\b",
    # Any user home on either machine (Mac /Users/<u>, Linux /home/<u>) and Claude project dir names built from them.
    "owner home path": re.escape(os.path.expanduser("~")) + r"\b|(?<![\w.])/(?:Users/(?!Shared\b)|home/)[a-z][\w.-]*"
                       r"|-(?:Users|home)-[a-z][\w.]*-Projects",
    "private key": r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}\b",
}
ALLOW_MAC = {"00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff", "11:22:33:44:55:66"}
for name, rx in REGEXES.items():
    for m in re.finditer(rx, text):
        if name == "MAC address" and m.group(0).lower() in ALLOW_MAC:
            continue
        hits.append(name)
        break

if hits:
    block("Commit/push would publish identity or private data (%s). Remove it, use placeholders, or move it to "
          ".private/. Use ~ instead of the home path. Matched categories only; nothing was printed." % ", ".join(sorted(set(hits))))
sys.exit(0)
