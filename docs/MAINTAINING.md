# Maintaining the master library

This repository is the **master**. Project copies are independent once installed; nothing syncs back
automatically. Improvements flow back by hand, generalised (see [TAILORING.md](TAILORING.md) §7).

## Layout

```
skills/<name>/SKILL.md     one folder per skill, flat (Claude Code finds skills only one level deep)
skills/<name>/references/  long material, read on demand
skills/<name>/scripts/     executable checks and helpers
skills/<name>/templates/   fill-in files the skill hands out
catalog.json               tiers, always-installed skills, name map, third-party skills, budgets
templates/                 skill skeleton, hooks, settings fragments, CI workflow, project README
tools/skillpack/           the installer/validator package (standard library only)
tests/                     pytest suite
docs/                      these guides (not copied into projects)
skills-lock.json           upstream sources and hashes of vendored third-party skills
```

`.claude/skills/` in this repository is a gitignored, generated install of `skills/` for dogfooding.
Never edit it by hand.

## Everyday commands

```bash
python tools/skillpack validate        # spec + library rules; non-zero on any error
python tools/skillpack build           # regenerate indexes and counts
python tools/skillpack build --check   # CI: fail if any generated region is stale
python -m pytest tests -q
```

## Adding a skill

1. Copy `templates/skill/SKILL.md` to `skills/<name>/SKILL.md`. The folder name and `name` must match.
2. Fill the frontmatter: a `description` that says what it does **and** `Use when ...` (300 characters
   at most; agents choose skills from this line alone), and `metadata` with `title`, `category`,
   `tier`, and `trigger_keywords`.
3. Write the nine sections. Put long material in `references/`, executable checks in `scripts/`.
4. `python tools/skillpack build && python tools/skillpack validate`. Nothing else is registered by
   hand: the orchestrator index, both READMEs, the counts, and the `AGENTS.md` block are generated.
5. Optional or add-on skills: set `metadata.install: "optional"` so they install only on request.

Validation fails on: a missing or mis-named `name`, over-long descriptions, missing sections or
metadata, an unknown `tier`, a backticked reference to a skill that does not exist, a folder with no
`SKILL.md`, a tailoring block in the master, and changed vendored upstream text.
Cross-references use backticked folder names (`database-migrations`); tool names (`pip-audit`) are
not mistaken for skills.

## Writing rules

- **Generic only.** No company, product, host, port, table, class, path, incident date, or person.
  Keep the lesson and phrase it with placeholders (`<db-instance>`). Run a leak search for the
  terms of whichever project you are backporting from before committing.
- **Verify-current-facts skills** (dependency upgrades, license scanning, API contracts, onboarding,
  setup, cloud services) must instruct the agent to check current documentation, never bake in a
  snapshot of tooling.
- **Rules need mechanisms.** Where a rule matters, ship the script, template, or permission snippet
  that enforces it, not only prose (`agent-verification-and-guardrails`).
- **Tier meaning.** `process` skills are baseline hygiene kept in every project; `persona` skills model
  a job; `practice` skills apply when the task shape matches; `supporting` skills are references for one
  tool and are conditional; `cloud-gcp` grows on demand through `gcp-skill-builder`.

## Third-party skills

`agent-browser` and `ponytail` are vendored. Keep the upstream text byte-for-byte outside the
`<!-- library-notes:begin -->` / `<!-- library-notes:end -->` block; put the library's own guidance in
the block. To update one:

1. Replace the upstream text above the block with the new upstream file.
2. `python tools/skillpack validate` prints the new hash; set `upstream_sha256` in `catalog.json` and
   update `skills-lock.json`.
3. Check the licence and run `dependency-data-risk-audit` on any new vendored skill first.

## Backporting from a project copy

1. `python tools/skillpack check --target <project>`: note "project-only" skills and tailoring blocks.
2. Read the project's versions **read-only** and compare with the master.
3. Generalise: strip identifiers, keep lessons, fold into the closest existing skill when it is a rule,
   create a new skill only when it is a distinct discipline.
4. Add tests or scripts when the lesson is mechanical. Validate. Leak-search. Commit.

## Releasing

Commit to a branch, open a pull request, let CI run (`validate`, `build --check`, `pytest`), and note
user-visible changes in `CHANGELOG.md`. Bump `__version__` in `tools/skillpack/__init__.py` when the
installer's behaviour or the manifest format changes; manifest changes need a migration in `adopt`.

## Known limits

- Hashes cover the master part of a skill. They detect edits, not intent: a trivial whitespace change
  outside the block still counts as an edit.
- The frontmatter parser supports only the YAML subset the library uses and rejects the rest loudly.
- Claude Code lists skill descriptions within a budget (about 1% of the context window). Keep
  descriptions short; the validator warns when the first-party total gets large.
- Other agents ignore Claude Code hooks and permission fragments.
