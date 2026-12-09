#!/usr/bin/python3
"""Create a Ryzentosh-<X> project repo skeleton from .agents/registry/projects.yaml.

  tools/new-project.py Ryzentosh-dGPU            # local skeleton + git init + first commit
  tools/new-project.py Ryzentosh-dGPU --github   # also create ownback/<name> (public) and push

Idempotent: existing files are never overwritten. The T3 project is created separately by the agent
(t3_project_create), and its id is recorded in projects.yaml.
"""
import argparse
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "tools/templates"
YEAR = str(datetime.date.today().year)
TODAY = datetime.date.today().isoformat()


def registry():
    """Tiny parser for projects.yaml (no PyYAML on stock macOS): name -> {key: value}."""
    out, cur, key = {}, None, None
    for line in (ROOT / ".agents/registry/projects.yaml").read_text().splitlines():
        if re.match(r"^  [A-Za-z][\w-]*:\s*$", line):
            cur = line.strip()[:-1]; out[cur] = {}; key = None
        elif cur and re.match(r"^    \w+:", line):
            k, _, v = line.strip().partition(":")
            v = v.split("  #")[0].strip()
            key = k
            out[cur][k] = "" if v == ">" else v
        elif cur and key and line.startswith("      "):
            out[cur][key] = (out[cur][key] + " " + line.strip()).strip()
    return out


def write(p, text, mode=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() or p.is_symlink():
        return False
    p.write_text(text)
    if mode:
        os.chmod(p, mode)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--github", action="store_true")
    a = ap.parse_args()
    reg = registry()
    if a.name not in reg or a.name == "Ryzentosh":
        sys.exit("new-project: %s is not a project in projects.yaml" % a.name)
    meta = reg[a.name]
    short = a.name.split("-", 1)[1]
    lic = meta.get("license", "BSD-3-Clause")
    scope = meta.get("scope", "")
    release = meta.get("release", "")
    deps = meta.get("depends_on", "[]")
    P = ROOT / a.name
    P.mkdir(exist_ok=True)
    is_efi = short == "EFI"

    lic_text = (TPL / "licenses" / ("%s.txt" % lic)).read_text()
    lic_text = lic_text.replace("[year]", YEAR).replace("[fullname]", "ownback and the Ryzentosh contributors")
    write(P / "LICENSE", lic_text)

    write(P / "README.md", """# {name}

{scope}

Part of [Ryzentosh](https://github.com/ownback/Ryzentosh): macOS Tahoe on an AMD PC, built to behave like a Mac Apple designed and
supports. Written by AI agents. Apple is not involved in this project.

**Status:** research. Nothing here is ready to install yet. See [docs/Humans](docs/Humans/) and the
[compatibility matrix](https://github.com/ownback/Ryzentosh/blob/main/docs/Hardware/COMPATIBILITY_MATRIX.md).

**Releases:** {release}

## Reference hardware
AMD Ryzen 9 7900X3D · Radeon RX 7900 XTX (XFX) · ASUS ROG STRIX B650E-I · macOS 26.7.1 (25G241) · OpenCore 1.0.8.

## Contributing
See [CONTRIBUTING.md](https://github.com/ownback/Ryzentosh/blob/main/CONTRIBUTING.md). AI agents: read [AGENTS.md](AGENTS.md).

License: {lic}. Third-party code and its origins are listed in [PROVENANCE.md](PROVENANCE.md).
""".format(name=a.name, scope=scope, release=release, lic=lic))

    write(P / "CLAUDE.md", """# {name}

**Run `/ryzentosh` first.** In this repo you are the **Project Architect** for the current issue or PR (or a Worker if you were started with a brief).

- Scope: {scope}
- Memory: `docs/LLMs/BRIEF.md` (what this repo is for), `STATE.md` (now), `ARCHITECTURE.md`, `INTERFACES.md`, `TESTPLAN.md`, `decisions/ADR-*`.
- Global rules, roles, pipeline, EFI safety, models, licensing: `~/Projects/Ryzentosh/.agents/skills/ryzentosh/` (symlinked at `.agents/skills/ryzentosh`).
- Never write to an ESP or the live system directly. EFI candidates are staged only through the control plane's `tools/efi-stage` with the EFI lock held (efi-and-boot.md).
- Rule: work until fixed and settled; keep conversations short for the sake of the context. Issue and PR threads run in their own worktrees.
- License {lic}: keep SPDX headers and update `PROVENANCE.md` for any derived code.
- `docs/LLMs/STATE.md` is updated by the developer inside the PR that changes this component.
""".format(name=a.name, scope=scope, lic=lic))
    write(P / "AGENTS.md", "# Agent instructions\n\nLoad `.agents/skills/ryzentosh/SKILL.md` before work. In component repos this is linked from the Ryzentosh control plane. If missing, consult https://github.com/ownback/Ryzentosh/tree/main/.agents/skills/ryzentosh.\n\n- This project owns its code and human-created issues. AI-discovered work is tracked in ownback/Ryzentosh with a target component.\n- The Project Architect owns technical investigation, planning, and engineering coordination here. The Root Orchestrator only routes AI issue links; the PR thread merges after explicit owner approval (ADR-0008).\n- Follow the fresh Issue-thread then fresh PR-thread workflow; keep handoffs short and durable.\n- For relevant driver work, complete Apple reverse engineering before planning. No shipped workarounds; never claim Apple approval.\n- Read licenses before using external material, preserve privacy; STATE.md changes ride in the component PR.\n")
    write(P / "NOTICE.md", "# Notices\n\n%s, Copyright (c) %s ownback and the Ryzentosh contributors. Licensed under %s.\n\nThird-party notices are added here when third-party code is included (see PROVENANCE.md).\n" % (a.name, YEAR, lic))
    write(P / "PROVENANCE.md", "# Provenance\n\nEvery file derived from third-party code gets one row. Study-only sources (Vermilion, NullMoth, nullarc, GPL amdgpu logic in non-GPL repos) are never copied.\n\n| File | Source repo @ commit | Source path | License | What changed |\n|---|---|---|---|---|\n")
    write(P / "CHANGELOG.md", "# Changelog\n\nFormat: [Keep a Changelog](https://keepachangelog.com/). Release stages: research → alpha → beta → stable.\n\n## [Unreleased]\n- Repository created from the Ryzentosh skeleton (%s).\n" % TODAY)
    write(P / ".gitignore", "build/\nDerivedData/\n*.xcuserstate\nxcuserdata/\n.DS_Store\n._*\n/temp/\n/.private/\n.claude/settings.local.json\n.claude/worktrees/\n" + ("EFI/OC/config.local.plist\n" if is_efi else ""))

    L = P / "docs/LLMs"
    write(L / "BRIEF.md", "# BRIEF: %s\n\n**Scope:** %s\n\n**Release artifact:** %s\n\n**Depends on:** %s\n\n**Parity targets:** see the rows for this project in the control plane's COMPATIBILITY_MATRIX.md.\n\n**Out of scope:** anything another Ryzentosh repo owns (see projects.yaml).\n" % (a.name, scope, release, deps))
    write(L / "STATE.md", "# STATE: %s\n\nUpdated: %s by the Set-Up Agent Helper.\n\n## Phase\nResearch. The skeleton exists and no work has started.\n\n## In flight\nNothing.\n\n## Next step\nThe first scoped issue starts a `<COMP>: Issue #N` thread (see the control plane's ROADMAP.md and ADR-0008).\n\n## Blockers\nNone.\n" % (a.name, TODAY))
    write(L / "ARCHITECTURE.md", "# ARCHITECTURE: %s\n\nMaintained by the Project Architect with repo-scout evidence. Empty until code exists.\n\n## Components\n\n## Entry points\n\n## Build targets\n" % a.name)
    write(L / "INTERFACES.md", "# INTERFACES: %s\n\nExternal contracts: IOKit classes and properties, user-client selectors, plist keys, files installed, interfaces consumed from other Ryzentosh repos.\n" % a.name)
    write(L / "TESTPLAN.md", "# TESTPLAN: %s\n\n| Parity target | Test | Host or device | Status |\n|---|---|---|---|\n" % a.name)
    write(L / "decisions/.gitkeep", "")
    write(L / "re/.gitkeep", "")
    write(P / "docs/Humans/README.md", "# %s for humans\n\nWhat this component does, how to install it, how to remove it, and the known issues. Filled in once there is a release.\n" % a.name)

    if is_efi:
        write(P / "EFI/README.md", "# EFI\n\nHand-maintained OpenCore tree (`EFI/OC`, `EFI/BOOT`) for the reference machine. `config.plist` holds **placeholders** for SMBIOS identity (PlatformInfo → Generic: SystemSerialNumber, MLB, SystemUUID, ROM). Generate your own with OpenCore's `macserial`, see docs/Humans/INSTALL.md. Kexts come from the Ryzentosh component releases and upstream releases listed in `docs/LLMs/KEXTS.md`.\n")
    else:
        for d in ("src", "tests", "tools"):
            write(P / d / ".gitkeep", "")

    G = P / ".github"
    write(G / "PULL_REQUEST_TEMPLATE.md", "## Source issue\n<!-- Human component issue or central AI issue; use Fixes #N or Fixes ownback/Ryzentosh#N. -->\n\n## Plan and acceptance criteria\n\n## Implementation summary\n\n## Apple behavior evidence\n<!-- Link reverse-engineering note/build/symbol when applicable. -->\n\n## Tests and build evidence\n\n## Human test checklist\n<!-- Exact setup, steps, duration, expected result, metrics/logs, pass/fail criteria, rollback. -->\n\n## Risk and rollback\n\n## Provenance\n\n## Models used (<model>/<effort> per stage)\n")
    write(G / "CODEOWNERS", "* @ownback\n")
    write(G / "VOUCHED.td", "# Contributors whose PRs may be merged (one GitHub login per line).\nownback\n")
    write(G / "ISSUE_TEMPLATE/config.yml", "blank_issues_enabled: false\ncontact_links:\n  - name: Questions and ideas\n    url: https://github.com/ownback/Ryzentosh/discussions\n    about: Use Discussions for questions and ideas.\n")
    write(G / "ISSUE_TEMPLATE/bug.yml", """name: Bug report
description: Something behaves differently from a real Mac
labels: [bug, triage]
body:
  - type: textarea
    id: expected
    attributes: {label: What a real Mac does, description: The parity target}
    validations: {required: true}
  - type: textarea
    id: actual
    attributes: {label: What happens instead}
    validations: {required: true}
  - type: textarea
    id: repro
    attributes: {label: Steps to reproduce}
  - type: input
    id: build
    attributes: {label: macOS build and component version, placeholder: "25G241, %s v0.1.0"}
  - type: textarea
    id: logs
    attributes: {label: Logs (sanitized), description: "No serials, MAC addresses or SMBIOS identity", render: text}
""" % a.name)
    write(G / "ISSUE_TEMPLATE/hardware-report.yml", """name: Hardware report
description: Report how this component behaves on your hardware (other RX 7900 XTX / AM5 owners welcome)
labels: [hardware-report]
body:
  - type: input
    id: gpu
    attributes: {label: GPU and subsystem ID, placeholder: "RX 7900 XTX, 1002:744c rev c8, subsys 1eae:7901"}
  - type: input
    id: vbios
    attributes: {label: VBIOS version}
  - type: input
    id: board
    attributes: {label: Motherboard and BIOS version}
  - type: input
    id: monitor
    attributes: {label: Monitor model (or EDID PNP and product code)}
  - type: input
    id: macos
    attributes: {label: macOS build and OpenCore version}
  - type: textarea
    id: report
    attributes: {label: Sanitized boot report or inventory, description: "Output of tools/inventory.py (docs/Hardware/DEVICE_INVENTORY.md). Never include serials or MAC addresses.", render: text}
  - type: textarea
    id: result
    attributes: {label: What worked and what didn't}
""")
    write(G / "workflows/ci.yml", """name: CI
on:
  push: {branches: [main]}
  pull_request:
permissions: {contents: read}
jobs:
  checks:
    runs-on: macos-15
    steps:
      - uses: actions/checkout@v4
      - name: Privacy scan (no SMBIOS values, MACs or home paths)
        run: |
          set -e
          if git grep -nE '<key>(SystemSerialNumber|MLB|SystemUUID|ROM)</key>' -- '*.plist' | grep -v PLACEHOLDER; then
            # each match must be followed by a placeholder value
            for f in $(git grep -lE '<key>(SystemSerialNumber|MLB|SystemUUID)</key>' -- '*.plist'); do
              /usr/bin/python3 -c "import plistlib,sys;g=plistlib.load(open('$f','rb')).get('PlatformInfo',{}).get('Generic',{});bad=[k for k in ('SystemSerialNumber','MLB','SystemUUID') if g.get(k) and 'PLACEHOLDER' not in str(g.get(k)) and set(str(g.get(k)))-set('0-')];sys.exit('identity in %s: %s'%('$f',bad) if bad else 0)"
            done
          fi
          ! git grep -nE '\\b([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\\b' -- . ':!*.md' || { echo 'MAC-like string found'; exit 1; }
          ! git grep -nE '/(Users|home)/[a-z]+' -- . ':!.github/*' || { echo 'home path found'; exit 1; }
      - name: SPDX headers on sources
        run: |
          missing=$(git ls-files '*.c' '*.cpp' '*.h' '*.hpp' '*.m' '*.mm' '*.swift' '*.rs' | while read f; do head -5 "$f" | grep -q SPDX-License-Identifier || echo "$f"; done)
          [ -z "$missing" ] || { echo "Missing SPDX header:"; echo "$missing"; exit 1; }
      - name: Plist lint
        run: git ls-files '*.plist' | xargs -I{} plutil -lint {} || true
      - name: Build and test (when the repo has a build)
        run: |
          if [ -x tools/ci.sh ]; then tools/ci.sh; else echo "no tools/ci.sh yet"; fi
""")
    write(G / "workflows/pr-labels.yml", """name: PR labels
on:
  pull_request_target: {types: [opened, synchronize, reopened]}
permissions: {pull-requests: write, contents: read}
jobs:
  label:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/github-script@v7
        with:
          script: |
            const pr = context.payload.pull_request;
            const n = pr.additions + pr.deletions;
            const size = n < 10 ? 'XS' : n < 100 ? 'S' : n < 500 ? 'M' : n < 1500 ? 'L' : 'XL';
            const {data: f} = await github.rest.repos.getContent({owner: context.repo.owner, repo: context.repo.repo, path: '.github/VOUCHED.td', ref: pr.base.ref}).catch(() => ({data: null}));
            const vouched = f ? Buffer.from(f.content, 'base64').toString().split('\\n').map(s => s.trim()).filter(s => s && !s.startsWith('#')) : [];
            const labels = ['size:' + size, vouched.includes(pr.user.login) ? 'vouch:vouched' : 'vouch:unvouched'];
            const current = pr.labels.map(l => l.name).filter(l => !l.startsWith('size:') && !l.startsWith('vouch:'));
            await github.rest.issues.setLabels({owner: context.repo.owner, repo: context.repo.repo, issue_number: pr.number, labels: current.concat(labels)});
""")
    write(P / ".claude/settings.json", (ROOT / ".claude/settings.json").read_text())
    write(P / ".agents/state/.gitkeep", "")
    subprocess.run([str(ROOT / "tools/link-shared.sh"), str(P)], check=True)

    if not (P / ".git").exists():
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=P, check=True)
    subprocess.run(["git", "add", "-A"], cwd=P, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=P).returncode != 0:
        subprocess.run(["git", "commit", "-q", "-m", "Skeleton from the Ryzentosh control plane\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"], cwd=P, check=True)
    print("skeleton ready:", P)

    if a.github:
        exists = subprocess.run(["gh", "repo", "view", "ownback/" + a.name], capture_output=True).returncode == 0
        if not exists:
            subprocess.run(["gh", "repo", "create", "ownback/" + a.name, "--public", "--description",
                            (scope[:300] + ("…" if len(scope) > 300 else "")), "--source", str(P), "--remote", "origin", "--push"], check=True)
        print("github: https://github.com/ownback/%s" % a.name)


if __name__ == "__main__":
    main()
