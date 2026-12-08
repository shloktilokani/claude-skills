# Installing the skills library into a project

One tool does everything: `python tools/skillpack <command>`, run from a clone of this repository.
It uses only the Python 3.9+ standard library. Replace `<project>` with the project's root folder.

## 1. Pick your situation

| Situation | Run |
|---|---|
| **New project, Claude Code** | `python tools/skillpack install --target <project>` |
| **New project, other agents** (Codex, Cursor, Gemini CLI, Copilot, Antigravity, ...) | `python tools/skillpack install --target <project> --agents codex,cursor` |
| **Several agents at once** | `--agents claude,codex` (or `--agents all`) |
| **Existing project that already has a copy** of these skills (manual copy, an older installer, hand-tailored) | `python tools/skillpack adopt --target <project> --dry-run`, then `adopt` |
| **Existing project that has none** | Treat it as new, but read the first-day notes below |

Add `--dry-run` to any command to see what would change without writing anything.

```bash
python tools/skillpack agents                    # which folders and instruction files each agent reads
python tools/skillpack list                      # what an install contains, by tier
python tools/skillpack install --target ../my-app --dry-run
```

## 2. What an install writes

| Agent | Skills folder | Instruction file (a delimited block is added) |
|---|---|---|
| Claude Code | `.claude/skills/` (plus `_templates/` and a project README) | `CLAUDE.md` |
| Codex, Cursor, Antigravity, Gemini CLI, Copilot, others | `.agents/skills/` | `AGENTS.md` (and `GEMINI.md` for Gemini) |

- The orchestrator is installed as `_orchestrator` for Claude Code and as `orchestrator` elsewhere
  (the standard allows no underscores); in-library paths are rewritten to match.
- Four skills always travel with any subset: the orchestrator, `agent-operating-principles`,
  `agent-verification-and-guardrails`, and `codebase-security-auditor`.
- Optional skills (currently `ponytail`) install only with `--with ponytail`.
- A `.skillpack-manifest.json` in each skills folder records what was installed. Commit it.
- Files you already have are never replaced: `CLAUDE.md`/`AGENTS.md`/`GEMINI.md` only get a block
  between `<!-- BEGIN skillpack ... -->` and `<!-- END skillpack -->` (your text and line endings
  are untouched), and a skill you edited is kept, not overwritten.

### Choosing a subset

```bash
python tools/skillpack install --target <project> --exclude mobile-developer,ml-engineer,mlops-engineer
python tools/skillpack install --target <project> --skills backend-developer,database-migrations
```

Excluded skills **and a `--skills` selection** are remembered in the manifest: `update` and later
installs never add the others back. `--skills all` clears a remembered selection. Deleting a skill
folder in the project has the same effect. To bring one back: `--skills name` or `--with name`.
Unknown names are an error, not silently ignored. Keep the process skills; trim persona and
practice skills the project will never use (for example the LLM group in a project with no LLM).

## 3. Staying current

```bash
python tools/skillpack check  --target <project>     # read-only: what is stale, tailored, new, project-only
python tools/skillpack update --target <project>     # re-run install for the agents in the manifest
```

`check` reports each skill as one of:

| Status | Meaning | What to do |
|---|---|---|
| up to date | Matches the master | nothing |
| update available | Master changed, project copy untouched | `update` |
| tailored + master changed | Edited outside the tailoring block **and** the master changed | merge by hand, then `install --force --skills NAME` (the tailoring block is kept) |
| unmanaged | Present but not in the manifest | `adopt` |
| project-only | Not in the master | generalise it into the master, or `skillpack acknowledge --target . --skills a,b` |
| new in master | Added to the master since | `install` adds it, or `--exclude` declines it for good |
| removed in project / excluded | You deleted or excluded it | nothing; it stays out |

Tailoring blocks (see [TAILORING.md](TAILORING.md)) are not drift: a skill with one still shows "up to date".

Optional session reminder: copy `_templates/claude/hooks/skill_drift.py` into the project's
`.claude/hooks/`, wire it as in `_templates/claude/settings/hooks.example.json`, and set
`SKILLS_MASTER_DIR` to your clone in the project's `.claude/settings.local.json`. It reports a given
drift situation once.

## 4. Adopting an existing copy

`adopt` is for projects that already copied the skills. Always run `--dry-run` first. It:

1. moves hand-written `## Project Tailoring (...)`, `## Project Stack Notes (...)`, and
   "this copy only" sections into a tailoring block (so updates stop treating them as edits);
2. compares each skill with every version the master ever committed. A skill that equals an older
   master version is marked updatable; one that does not is marked "edited outside tailoring";
3. writes a manifest, records that the project keeps its own `CLAUDE.md`/`AGENTS.md`, and lists what
   the master has that the project lacks and what only the project has.

A skill that is "edited outside tailoring" (wording changes made inline) is left alone by `install`.
Before running `install --force --skills NAME` on it, **move the project's inline changes into the
tailoring block**, or they are replaced. Review with `git diff` after forcing.

What `--force` does and does not touch: it rewrites the files the master ships for that skill. It never
deletes files the project added (extra files, subfolders, `project/`), and it refuses to write
through a symlink or junction that leads outside the project. A file the master later removes stays
in the project until you delete it.

## 5. First-day notes for an existing project

- The security auditor and the codebase-setup guard act on day one: expect questions before any
  change to build, CI, or config files. That is intended.
- Run `codebase-auditor` (read-only) first to get a baseline before anything is changed.
- Do not let the agent restructure the project's existing documentation conventions; add the
  library's `.ai/` notes next to them (`documentation-maintainer`).
- If the project already has strong skills of its own with the same name as a master skill, keep
  yours and list the master's under `--exclude`.
- Claude Code loads a personal skill in `~/.claude/skills/<name>/` in preference to a project skill of
  the same name. If the two differ, the project copy and its tailoring are silently ignored.

## 6. Troubleshooting

| Message | Cause and fix |
|---|---|
| `target is the master library itself` | You pointed `--target` at this repository. |
| `... is corrupt` | The manifest is not valid JSON. Fix or delete it, then `adopt`. |
| `skillpack block is malformed` | A `BEGIN skillpack` marker has no `END` in an instruction file. Fix it by hand; the check runs before anything is written. |
| `cannot write ... (is it open in another program?)` | A read-only or locked file (common in cloud-synced folders). Close the program and retry. |
| A skill is "kept" on every run | It was edited outside the tailoring block. Move the edits into the block, or merge and `--force`. |
| Cursor/Copilot see each skill twice | They scan both `.claude/skills/` and `.agents/skills/` when you install for Claude plus them. Disable one location in that tool. |

Hooks and settings templates use Claude Code's format. For other agents, `skillpack check` gives the
same drift report, and the agent's own permission system replaces the settings templates.
