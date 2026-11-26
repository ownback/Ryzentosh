# Runbooks
- Boot test / promotion / rollback: `.agents/skills/ryzentosh/references/efi-and-boot.md` (tools: `tools/efi-lock`, `tools/efi-stage`)
- New project repo: create the GitHub repo from the skeleton (`tools/new-project.sh`, coming in setup step 3), `t3_project_create`, record the id in `.agents/registry/projects.yaml`, run `tools/link-shared.sh`
- Release: `.claude/agents/release-manager.md`; the pipeline's definition of done is in `references/pipeline.md`
- Hardware inventory: `/usr/bin/python3 tools/inventory.py` (raw output to `.private/inventory/`)
