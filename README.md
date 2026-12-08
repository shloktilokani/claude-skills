# Claude-Skills

A portable library of software-engineering skills for AI coding agents, in the open
[Agent Skills](https://agentskills.io/specification) format: persona roles (backend, DBA, SRE,
security, QA, ...), mandatory process skills, an agent constitution, practice skills (requirements,
testing, deployment, migrations, LLM architecture, database access, CSP, resilience, ...), and GCP
service skills. It works with Claude Code, OpenAI Codex, Cursor, Google Antigravity, Gemini CLI,
GitHub Copilot, and other compatible agents.

<!-- generated:counts:begin -->
**72 skills:** 1 meta, 2 agent constitution, 15 mandatory process skills, 27 persona roles, 19 practice skills, 4 supporting skills, 4 cloud provider: gcp.
<!-- generated:counts:end -->

This repository is the **master**. Projects get an independent copy; their own facts live in a
marked tailoring block that updates preserve.

## Quick start

```bash
python tools/skillpack install --target /path/to/project                      # Claude Code
python tools/skillpack install --target /path/to/project --agents codex,cursor
python tools/skillpack adopt   --target /path/to/project --dry-run            # project already has a copy
python tools/skillpack check   --target /path/to/project                      # drift report (read-only)
python tools/skillpack update  --target /path/to/project
```

Python 3.9+, standard library only. Existing files are never replaced, skills you edited are never
overwritten, and skills you trimmed are never re-added.

## Where things are

| Path | What it is |
|---|---|
| [`skills/`](skills/README.md) | The skills, one flat folder each. The index there is generated. |
| [`catalog.json`](catalog.json) | Tiers, always-installed skills, third-party skills. |
| [`templates/`](templates/README.md) | Skill skeleton, hooks, settings fragments, CI workflow. |
| [`tools/skillpack/`](tools/skillpack) | Installer and validator. |
| [`docs/INSTALL.md`](docs/INSTALL.md) | Install, update, adopt, troubleshoot. |
| [`docs/TAILORING.md`](docs/TAILORING.md) | Making skills project-specific without blocking updates. |
| [`docs/MAINTAINING.md`](docs/MAINTAINING.md) | Adding skills, validation rules, backporting, releasing. |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed. |

## Maintaining

```bash
python tools/skillpack validate && python tools/skillpack build --check && python -m pytest tests -q
```
