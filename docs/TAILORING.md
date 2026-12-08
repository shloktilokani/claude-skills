# Tailoring skills to a project

The master library is generic. A project makes it specific (commands, ports, table names,
conventions, decisions) **without editing the master part of a skill**, so master updates keep
flowing in. There are exactly two places for project content.

## 1. The tailoring block

Put project facts at the end of a skill's `SKILL.md`, between two marker lines that stand alone on
their own lines:

```markdown
<!-- project-tailoring:begin -->
## Project tailoring

- Local database: `<db-instance>` on port `<PORT>` (see `safe-database-access`).
- Test command: `<command>`. Never run it against the shared environment.
<!-- project-tailoring:end -->
```

- `skillpack update` replaces everything outside the block with the new master text and puts the
  block back unchanged.
- The block is not counted when `check` decides whether a skill was edited.
- There may be only one block per file. Two begin markers, or a begin without an end, is an error
  that stops the install for that file.
- Keep it short and factual. If a fact is true for any project, it belongs in the master instead.

## 2. The `project/` folder

Longer material goes in files under the skill's own folder, for example
`.claude/skills/database-migrations/project/conventions.md`. The installer never touches a skill's
`project/` folder and ignores it when hashing. Mention the file from the tailoring block so the agent
reads it.

## 3. What not to do

- Do not edit the master part of a skill (anything outside the block). The skill is then reported as
  "tailored outside the block", `update` skips it, and it falls behind the master until someone
  merges by hand.
- Do not edit `trigger_keywords` to steer routing. Claude Code does not read that field; it routes
  from the skill's `description`. Put routing hints for your project in the orchestrator's block.
- Do not rename a skill folder. Names are how skills refer to each other.

## 4. Project-only skills

A skill that exists only in your project gets its own folder (`<project>/.claude/skills/<name>/`),
written in the same shape (`templates/skill/SKILL.md`). Then:

1. List it in the **orchestrator's tailoring block** under a "this copy only" heading, so master rows
   can change without collisions.
2. If it holds reusable practice, **generalise it into the master**: strip names, hosts, ports,
   tables, incident dates, and people, keep the lessons, and add it under `skills/` there.
3. If it is genuinely project-specific, run
   `python tools/skillpack acknowledge --target <project> --skills <name>` so drift reports stop
   flagging it.

## 5. Recording decisions about the master

When you decide not to adopt something, say why in the orchestrator's block:

```markdown
### Checked and left out on purpose
- `mobile-developer`: no mobile code in this repository.
- `ml-engineer`, `mlops-engineer`: models are called as a service, never trained or served here.
```

Then `install --exclude mobile-developer,ml-engineer,mlops-engineer` makes it permanent. The next
maintainer will not re-add them or re-argue the decision.

## 6. Third-party skills (for example `ponytail`, `agent-browser`)

Keep the upstream text exactly as installed. Project rules go in the tailoring block, never inside the
upstream text, because an upstream update replaces the whole file and `skillpack update` only
re-appends the block. A same-named skill in `~/.claude/skills/` wins over the project copy in Claude
Code, so remove the personal copy on that machine if the project tailors the skill.

## 7. Sharing improvements back

Everything in a tailoring block is a candidate for the master. Periodically run
`python tools/skillpack check --target <project>` and look at "with tailoring block" and
"project-only". For each reusable lesson, open the master and add it to the right skill, generalised.
See [MAINTAINING.md](MAINTAINING.md).
