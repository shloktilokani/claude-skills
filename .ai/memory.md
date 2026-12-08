# Project memory

Append dated entries; supersede old ones explicitly rather than rewriting them.

## 2026-12-08 — Git and GitHub setup
- Repo put under git and published as `shloktilokani/claude-skills` (public), mirroring the setup of
  a project copy that was already on GitHub: CI (`test`), Security (actionlint + gitleaks), Dependabot
  for actions, CODEOWNERS, PR template, protected `main`, squash-only GitHub flow, auto-delete of
  merged branches. Policy summary lives in `CLAUDE.md` (not in `skills/github-operations`, which is
  the generic master copy and must stay project-free).
- Public because a free GitHub plan offers branch protection, secret scanning and push protection
  only on public repos.
- Agent git/gh access is tiered in `.claude/settings.json`: read-only allowed; all writes ask (local
  ones too); irreversible operations and token display denied.
- Attribution policy: no Claude attribution in commits or PRs (user decision).
- Hooks: routing reminder per prompt, guard + routing reminder per edit (denies `.claude/skills/`,
  the dogfood install), `.ai/memory.md` loader, docs-update reminder. The skill-drift hook is not used
  here: this repo is the master it compares against.
- Gotchas: `ask` beats `allow`, so a catch-all `ask: Bash(gh *)` would also prompt read-only
  commands; writes are listed explicitly instead. `git branch <name>` and `git config <key> <value>`
  are not listed (patterns would also catch read-only forms); create branches with `git switch -c`.
  `git fetch origin main:main` matches the allowed `git fetch*` rule but writes the local `main` ref;
  use `git switch main` + `git pull --ff-only` (both ask).
- CI runs on `ubuntu-24.04`, not `ubuntu-latest`: setup-python has no 3.9 build for Ubuntu 26.04,
  and 3.9 is the lowest version the README promises. Revisit when 3.9 support is dropped.
- Third-party skills: `ponytail` (MIT), `agent-browser` (Apache-2.0, upstream `vercel-labs/agent-browser`).
