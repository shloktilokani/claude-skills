# Changelog

## Unreleased

**Repository setup.** Put under git and published on GitHub. Added CI (`validate`, `build --check`,
`pytest` on Python 3.9), the security workflow from `templates/ci/security.yml` (actionlint, gitleaks),
Dependabot for pinned actions, CODEOWNERS, a PR template, `CLAUDE.md`, `.ai/` project memory, and
`.claude/settings.json` (tiered git/gh permissions, secrets deny, routing and memory hooks, a guard
against editing the `.claude/skills/` dogfood install). No change to skills or `skillpack`.

**Fix.** Test suite runs on Python 3.9 again (`write_text(newline=)` is 3.10+); CI now runs on
`ubuntu-24.04` because `ubuntu-latest` has no 3.9 build.

## 2.0.0 (restructure/v2)

**Layout.** Skills moved from `.claude/skills/` to a flat `skills/`; templates, docs, tests, and a
catalog added. `.claude/skills/` in this repository is now a gitignored dogfood install.

**skillpack v2** (package replacing `tools/skillpack.py`):
- Skill list generated from frontmatter: `build` / `build --check` replace roughly ten hand-edited lists.
- Project tailoring survives updates (marked block and `project/` folder); `adopt` migrates existing copies.
- Manifest v2 remembers excluded skills, merges agents across runs, and tracks support files.
- CRLF-insensitive hashing; junk files ignored; instruction-file blocks keep the file's line endings.
- Clear errors (no tracebacks) for corrupt manifests, malformed blocks, locked files, wrong targets.
- `validate` checks sections, metadata, tiers, cross-references, description budgets, vendored upstream text.
- Hardened after an independent review: `--force` never deletes project-added files, refuses symlink/junction
  escapes, tailoring markers may be indented, `--skills` selections persist across `update`,
  instruction-file problems are detected before anything is written, `--no-instructions` is honoured for
  every instruction file, newer manifest schemas are refused. 71 tests.

**Frontmatter.** Library keys (`title`, `category`, `tier`, `trigger_keywords`) moved under `metadata`;
every description rewritten as "what it does. Use when ..." and shortened (about 18 KB to 12 KB).

**New skills.** `safe-database-access`, `csp-strict-frontend`, `low-vision-dashboard-design`,
`chaos-resilience-engineering`; `ponytail` vendored as an optional skill.

**Backported rules** (generalised from four project copies): attribution-policy slot in
`github-operations`; VAPT checklist, security-posture test, endpoint inventory, and dependency-scan
procedure in `security-appsec-engineer`; production-baseline and spec-diff rules in
`api-contract-checker`; cost-per-request and load-test rules in `performance-engineer`; deploy-pipeline,
IAM, and traffic-shift rules in `deployment-strategy` and `gcp-cloud-run`; number formatting in
`data-presentation-standards`; richer `.ai/` notes and a data knowledge-base template in
`documentation-maintainer` (the task file is now `.ai/tasks.md`; `.ai/task.md` is still accepted); an
autonomous-plan template; and smaller rules in a dozen other skills.

**Templates.** Python drift and path-guard hooks replace the bash drift script; new settings fragments
(master-readonly, secrets-deny, memory hooks) and a CI security workflow.

**Security fixes in shipped scripts.** The read-only database wrapper now rejects backslashes (mysql client
commands such as `\!` ran shell commands); the CSP linter refuses to run on a missing folder instead of
reporting a clean pass and also sees single-quoted attributes; the path-guard hook normalises `..`, case,
and drive forms; `contrast.js` rejects empty or invalid input.

**Fixed.** Dangling `backend-engineer` reference; installer re-adding trimmed skills; docs overwritten
on install; CRLF checkouts looking "tailored"; committed `.pyc`; the orchestrator's contradictory counts.

**Migration for existing project copies.** `python tools/skillpack adopt --target <project> --dry-run`,
then read [docs/INSTALL.md](docs/INSTALL.md) §4. The old `NEW_PROJECT_SETUP.md`,
`EXISTING_PROJECT_SETUP.md`, and `MULTI_AGENT_SETUP.md` are replaced by `docs/INSTALL.md`.
