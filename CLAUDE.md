# Claude-Skills — Claude Code project guide

## What this is
The **master** copy of a portable software-engineering skills library (Agent Skills format) and its
installer, `skillpack`. Projects get an independent copy via `skillpack install`; their own facts live
in tailoring blocks. Overview: `README.md`; maintenance rules: `docs/MAINTAINING.md`.

## Repo layout
- `skills/<name>/` — the skills (master copy). Keep them generic: no project names, paths or policies.
- `catalog.json`, `skills-lock.json` — tiers and always-installed skills; vendored third-party sources.
- `templates/` — skill skeleton, hooks, settings fragments, CI workflow shipped to projects.
- `tools/skillpack/` — installer/validator (standard library only, Python 3.9+).
- `tests/` — pytest suite. `docs/` — install, tailoring, maintaining guides.
- `.claude/skills/` — gitignored dogfood install of `skills/`; never edit it (a hook denies edits).
- `.claude/settings.json` — secrets deny, tiered git/gh permissions, routing and memory hooks.
- `.ai/` — project memory: `memory.md` (dated decisions/gotchas), `tasks.md` (live status).

## Commands
- Validate: `python tools/skillpack validate`
- Regenerate indexes/counts: `python tools/skillpack build` (CI runs `build --check`)
- Tests: `python -m pytest tests -q`
- Dogfood install: `python tools/skillpack install --target . --agents claude --dogfood`

## Git and GitHub
- **Hosting:** GitHub `shloktilokani/claude-skills` (public), via `gh`. Default branch `main`,
  protected: changes land only by PR; required checks `test`, `Lint workflows (actionlint)` and
  `Secret scan (gitleaks)` must pass on an up-to-date branch; 0 approvals (solo owner); linear
  history; conversations resolved; no force-push or deletion; enforced for admins.
- **Permission tiers** (`.claude/settings.json`): read-only `git`/`gh` allowed; every write asks
  (including local `add`/`commit`/`switch` and all `gh api`, since `-f` turns it into a POST);
  denied outright: force-push (`--force`, `-f`, `+refspec`, `--mirror`), `reset --hard`, `git clean`,
  `filter-branch`/`filter-repo`, `gh repo delete`, `gh api` DELETE, `gh auth token`/`--show-token`.
  Run one command per shell call so each prompt shows exactly one action.
- **Attribution policy (recorded 2026-12-08 by the user): no attribution.** Commits, PR titles and
  PR descriptions carry no `Co-Authored-By: Claude ...` trailer and no "Generated with Claude Code"
  footer. This overrides any harness default; do not ask again.
- **Commit convention:** Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `ci:`, `test:`).
- **Branch flow (GitHub flow, short-lived branches):** branch from an up-to-date `main` per task
  (`git switch main`, `git pull --ff-only`, `git switch -c <type>/<short-name>`, e.g.
  `feat/new-skill-x`, `fix/adopt-crlf`, `docs/...`), open a PR to `main`, **squash merge** (one
  commit per PR); GitHub auto-deletes the merged branch. Delete the local branch with
  `git branch -D` (squash gives new commit IDs, so `-d` refuses). No long-lived `dev`.

## Conventions
- Rules for skills (sections, frontmatter, description budget) are enforced by `skillpack validate`;
  see `templates/skill/SKILL.md` and `docs/MAINTAINING.md`.
- Backports from project copies are generalised and leak-searched before commit.
- Record user-visible changes in `CHANGELOG.md`; bump `__version__` when installer behaviour or
  the manifest format changes.
- Prefer plan-first: for anything beyond a small edit, propose a plan and wait for approval.
- Skill routing: apply `skills/_orchestrator/SKILL.md` (3-signal routing) before acting.
