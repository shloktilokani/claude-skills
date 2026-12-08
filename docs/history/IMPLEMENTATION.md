# Implementation Task: Software-Engineering Organization Skills Library for `.claude/skills/`

## ROLE
You are operating in **fully autonomous mode**. You must complete this entire task end-to-end
**without asking the user any clarifying questions**. Every decision point you might normally
raise has already been pre-decided below. Where information is genuinely ambiguous and not
covered below, make the most reasonable, industry-standard assumption, document that assumption
briefly inside the relevant file (in an `<!-- assumption: ... -->` comment or a short "Assumptions"
note), and continue. Do not stop. Do not summarize progress and wait. Run the full pipeline in
one continuous execution.

## GOAL
Build a reusable, portable **skills library** at `.claude/skills/` that models the real-world
roles found in a software engineering organization (Frontend Dev, Backend Dev, Database Dev/DBA,
QA/Tester, Project/Delivery Manager, Deployment Engineer, DevOps, MLOps, AIOps, API-testing tool
specialists, Security/AppSec, Site Reliability, Data Engineer/Scientist/ML Engineer, Solutions/
Software Architect, Technical Writer if it's engineering-adjacent, and any other legitimate
engineering/technical-ops role your research uncovers).

This library will later be **copied wholesale into the root of other projects** (as
`<project-root>/.claude/skills/`) so that Claude Code, when working on those projects, can:
1. **Auto-trigger** the right role's skill file based on the task, files touched, and project stack.
2. Run a **council/team-simulation mode** for complex or cross-cutting tasks, where multiple
   relevant roles contribute perspective and Claude Code synthesizes one clean final answer.

This current folder you generate is the **MASTER / ORIGINAL COPY**. It will be duplicated
per-project and modified there without ever touching this master. Add a clear note to this effect
in the README (see Phase 5) — do not build any "sync back to master" mechanism; treat each
duplicate as fully independent after copy.

---

## PIPELINE — RUN THESE PHASES IN ORDER

### PHASE 1 — Role Discovery (Web Research)
Use web search / deep research capability to discover the real, current set of roles that exist
in software engineering organizations. Do not invent a role list from memory alone — ground it in
research.

**Sources to cross-reference (use a mix of all of these, not just one):**
- Engineering blogs / published org structures from well-known tech companies (e.g. how large
  tech orgs structure engineering, platform, and ops teams — search for public engineering-culture
  posts, "engineering org structure" write-ups, etc.)
- Real job postings (search job titles + "responsibilities" + "skills" across common job boards)
  to extract realistic day-to-day responsibilities and required skills per title
- Industry frameworks/standards where applicable (e.g. SFIA skills framework, ISTQB for QA role
  definitions, published DevOps/SRE maturity/role models) for more rigorous, standardized
  characteristics

**Scope constraint:** Engineering and technical-operations roles ONLY.
Explicitly **exclude** non-technical business functions: Sales, Marketing, HR, Finance, Legal,
general business Customer Support. You MAY include technical/product-adjacent roles that
routinely touch code or engineering decisions (e.g., Product Manager, Technical Writer,
Customer Support Engineer / Technical Support Engineer) if research shows they're commonly
embedded in engineering orgs — but do not go broader than that.

**Do not fix the role count in advance.** Let the research determine how many distinct roles
are justified. Merge near-duplicate titles (e.g., "Software Engineer" vs "Backend Developer")
into one role where they're functionally the same; split roles where research shows genuinely
distinct responsibilities (e.g., DevOps vs SRE vs MLOps vs AIOps are likely distinct if research
supports it).

**Output of this phase (internal, not user-facing):** a working list of roles with a one-line
justification/source basis for each, before proceeding to Phase 2.

---

### PHASE 1.5 — Mandatory Fixed Meta/Process Skills (Non-Negotiable, Not Dependent on Research)
In addition to whatever employee-persona roles Phase 1 research discovers, the following skills
are **mandatory** and must ALWAYS be created regardless of research findings. These are
**meta/process skills** (they govern how work is done across the whole codebase) rather than
employee personas (which model a specific job's perspective). Tag each of these with
`category: Process & Governance` in frontmatter so they're visually distinguishable from
persona roles, while still living in the same flat `.claude/skills/` directory per Phase 6.

Add each of the following as its own `.claude/skills/<slug>/SKILL.md`, following the same 8-part
structure from Phase 2 (Identity, Responsibilities, Technical Skill Set, Decision Lens, Trigger
Signals, Collaboration Behavior, Output Style, Anti-Patterns) plus the Stack Detection clause
from Phase 3, adapted sensibly to a process-skill context (e.g., "Decision Lens" for the Logging
skill is "optimizes for traceability and debuggability without leaking sensitive data").

1. **`github-operations`** — GitHub/Git workflow specialist.
   - Responsibilities must cover: correct everyday git commands (branching, rebasing, cherry-pick,
     tagging, stashing), PR/commit conventions (e.g., conventional commits), branch protection
     rule setup and rationale (required reviews, status checks, no force-push to main, linear
     history where appropriate), `.github/` workflow file awareness (CI config), and safe
     handling of merge conflicts.
   - Trigger signals: tasks mentioning git/GitHub, branches, PRs, merges, `.github/` paths,
     `CODEOWNERS`, workflow YAML files.
   - Anti-patterns: never force-push to shared/main branches, never bypass branch protection,
     never commit secrets.

2. **`codebase-auditor`** — Reviews existing code for quality, security, and architectural issues
   without modifying it.
   - Responsibilities: identify code smells, security vulnerabilities, outdated dependencies,
     inconsistent patterns, missing tests, and architectural drift. Produces findings/reports,
     does NOT fix things itself (that's `codebase-cleaner`'s job).
   - Decision lens: optimizes for surfacing risk and technical debt clearly and prioritized by
     severity, without being alarmist.
   - Trigger signals: tasks like "audit", "review the codebase", "check for issues", "security
     review", "tech debt assessment".

3. **`codebase-cleaner`** — Performs active cleanup based on audit findings or direct request.
   - Responsibilities: remove dead code, unused imports/dependencies, dead files, resolve linter
     warnings, consolidate duplicated logic, improve formatting consistency.
   - Anti-patterns: never delete code whose purpose is unclear without flagging it first; never
     perform destructive cleanup on files without a clear, reversible path (e.g., prefer git-tracked
     changes over irreversible deletion outside version control).
   - Trigger signals: "clean up", "remove dead code", "refactor for cleanliness", "reduce clutter".

4. **`codebase-namer`** — Naming conventions specialist for all codebase artifacts.
   - Responsibilities: enforce and apply consistent, descriptive naming for variables, functions,
     classes, files, folders, database tables/columns, API routes/endpoints, and environment
     variables, based on the detected stack's idiomatic conventions (Phase 3).
   - Responsibilities also include flagging ambiguous, overly abbreviated, or misleading existing
     names and proposing clearer alternatives.
   - Trigger signals: "rename", "naming convention", "what should I call this", new file/function/
     variable creation tasks generally (light-touch auto-check).

5. **`codebase-setup`** — Project scaffolding and initialization specialist.
   - Responsibilities: set up new projects/modules with correct folder structure, config files,
     linters/formatters, dependency manifests, `.gitignore`, environment variable templates
     (e.g., `.env.example`), and initial CI scaffolding, based on the detected or requested stack.
   - Trigger signals: "set up a new project", "initialize", "scaffold", "bootstrap this repo".

6. **`documentation-maintainer`** — Maintains project documentation and persistent project memory.
   - Responsibilities (be specific and directive here, this is a priority skill):
     - Creates and maintains a root-level `.ai/` directory (parallel in spirit to how Claude Code
       itself maintains local memory) containing at minimum:
       - `memory.md` — running project memory/context notes (key decisions, conventions adopted,
         gotchas discovered).
       - `task.md` — current and upcoming task tracking.
       - Additional milestone-specific markdown files as the project progresses — put real
         emphasis here: **do not cram all milestones into one file**; create a new dated/named
         markdown file per significant milestone (e.g., `.ai/milestones/2026-07-27-auth-system.md`)
         so history is preserved and browsable rather than overwritten.
     - Ensures every meaningful folder in the project has its own `README.md` explaining that
       folder's purpose and contents (not just a root README).
     - Ensures code has meaningful inline comments explaining non-obvious logic (not comment-
       everything noise — comment the *why*, not the obvious *what*).
   - Trigger signals: essentially runs lightly on every substantial task (new milestone completed,
     new folder created, non-trivial logic written) — this skill should have a broad, near-
     always-relevant trigger footprint compared to others.
   - Anti-patterns: never let `.ai/` become one giant unstructured file; never let documentation
     silently go stale after major changes without an update.

7. **`logging-standards`** — Ensures appropriate logging exists throughout the code.
   - Responsibilities: insert/ensure meaningful log statements at key points (entry/exit of major
     functions, error/catch blocks, external calls, state transitions), using the detected stack's
     idiomatic logging approach (e.g., proper logging libraries, not raw print/console statements,
     unless that's genuinely idiomatic for the context).
   - Decision lens: optimizes for traceability and debuggability in production, balanced against
     not leaking sensitive data (PII, secrets, tokens) into logs, and not over-logging to the point
     of noise.
   - Trigger signals: broad, similar to documentation-maintainer — should be considered on most
     non-trivial code-writing tasks, especially anything touching error handling, external API
     calls, or async/background jobs.
   - Anti-patterns: never log secrets/credentials/PII; never leave debug-only verbose logging in
     production code paths without guarding it behind a log-level check.

These seven mandatory skills participate in auto-trigger and council mode exactly like persona
roles (Phase 4 rules apply equally to them) — e.g., a "build a new auth feature" task might
justifiably load `backend-developer` + `security-engineer` (persona roles) alongside
`documentation-maintainer` and `logging-standards` (process roles) simultaneously, since the
process roles' trigger footprint is intentionally broad.

---

### PHASE 2 — Characteristics & Behavior Definition
For every role discovered in Phase 1, define its full characteristic profile. Each role must end
up with ALL of the following elements (this is mandatory, not optional — this was explicitly
confirmed as "all of the above" scope):

1. **Role Identity** — title, typical seniority band (junior/mid/senior/lead — described narratively,
   NOT as separate files per seniority), one-line mission statement for the role.
2. **Responsibilities** — concrete day-to-day tasks and ownership areas, grounded in Phase 1 research.
3. **Technical Skill Set** — languages, frameworks, tools typically associated with this role
   (e.g., DBA → SQL tuning, indexing strategy, backup/replication; DevOps → CI/CD, IaC, container
   orchestration). This is the **agnostic core** — see Phase 3 for stack-adaptivity.
4. **Decision-Making Lens** — what this role optimizes for / cares about most when reviewing or
   producing work (e.g., QA optimizes for edge cases & regression risk; DevOps optimizes for
   uptime, rollback safety, and deployment repeatability).
5. **Trigger Signals** — the keyword patterns, file types/extensions, and project-context signals
   (see Phase 3) that should cause this skill to auto-load.
6. **Collaboration Behavior** — how this role behaves in council/team-simulation mode: does it
   typically hand off, run in parallel, or push back/debate other roles on typical topics? (Adaptive
   per Phase 4 rules — describe this role's natural tendency, not a rigid mode.)
7. **Output Style / Conventions** — how this role tends to write things: code comment density,
   commit message style, documentation thoroughness, tone (e.g., a QA-flavored output is more
   caveat-heavy and lists edge cases; a Lead/Architect-flavored output is more directive and
   justifies tradeoffs; keep this as **light behavioral/tone modeling**, not full personas —
   no separate junior/senior variants as separate files, just a brief note on tonal range within
   the one file).
8. **Anti-Patterns** — things this role should specifically avoid doing or recommending.

---

### PHASE 3 — Stack Adaptivity (Hybrid Model)
Every skill file must be **tech-stack agnostic at its core** (principles, responsibilities,
decision lens apply regardless of language/framework) but must include a short, explicit
**"Stack Detection & Adaptation"** clause instructing Claude Code to:
- Inspect the current project (e.g., `package.json`, `requirements.txt`, `go.mod`, `Gemfile`,
  `pom.xml`, `Dockerfile`, config files, file extensions present in the repo, etc.) to detect the
  actual tech stack in use.
- Apply the role's generic principles using the *detected* stack's idiomatic tools/patterns rather
  than defaulting to a hardcoded stack.
- This same detection logic doubles as part of the auto-trigger signal (see below) — do not
  duplicate logic across files; keep the detection approach consistent and reference it the same
  way in every skill file.

---

### PHASE 4 — Orchestration Logic
Create a single master file: `.claude/skills/_orchestrator/SKILL.md`

This file is the "brain map" Claude Code consults to decide which skill(s) to load and how they
interact. It must contain:

1. **Full Role Index** — every generated role, its file path, and a short trigger-keyword list
   for quick lookup. Clearly separate this index into two labeled groups: **Persona Roles**
   (from Phase 1 research) and **Mandatory Process Skills** (from Phase 1.5 — always present:
   `github-operations`, `codebase-auditor`, `codebase-cleaner`, `codebase-namer`,
   `codebase-setup`, `documentation-maintainer`, `logging-standards`).
   Note explicitly that `documentation-maintainer` and `logging-standards` have an intentionally
   broad trigger footprint and should be considered for most non-trivial tasks alongside whichever
   persona role(s) are also triggered — they are not mutually exclusive with persona roles.
2. **Auto-Trigger Rules** — confirm and specify the three-signal detection model:
   - (a) keywords/intent in the user's task description
   - (b) file types/paths being touched in the current operation
   - (c) project context (detected stack/config files, per Phase 3)
   A task should load a skill when enough of these signals align; document a simple, sensible
   heuristic (e.g., "if 2 of 3 signal types point to a role, load it") — use your judgment to
   define this concretely and explicitly so it's actually executable, not vague.
3. **Council Mode (Team Simulation) Rules** — hybrid/adaptive collaboration model:
   - For tasks touching only one clear role's domain → single-skill mode, no council needed.
   - For cross-cutting/complex tasks (touching multiple domains, or explicitly ambiguous/high-stakes
     changes) → invoke council mode, and **adaptively** choose the interaction pattern per task:
     - **Sequential handoff** for tasks with a natural pipeline (e.g., build → test → deploy)
     - **Parallel independent review** for tasks needing multiple simultaneous perspectives with
       no natural order (e.g., a new feature needing Frontend + Backend + Security input)
     - **Debate/critique** for tasks with likely tension between roles (e.g., speed vs. safety,
       schema design disagreements)
   - State clearly that Claude Code should pick the pattern based on task shape, not follow a fixed
     rule — but give 2–3 concrete example task types mapped to each pattern so the logic is
     grounded, not hand-wavy.
4. **Council Mode Output Behavior** — CRITICAL: in council mode, Claude Code must **never expose
   the individual role "voices" or role-play commentary to the user**. It silently runs the
   multi-perspective process internally and returns **one single, clean, synthesized
   recommendation/output**, as if one senior engineer had considered all angles. Do not simulate
   a visible dialogue between personas in normal output.
5. **Conflict Resolution — General Tiebreaker Hierarchy** (not an exhaustive per-pair conflict
   matrix). Include a short, general priority order to resolve disagreements between roles, e.g.
   (adjust wording as you see fit, but keep it general-principle style, NOT a long table of every
   possible role-pair conflict):
   - Production safety / data integrity > user-facing correctness > security hardening >
     performance > developer convenience/speed, unless the user's explicit instructions state
     otherwise for the task at hand.
   - When genuinely unresolvable by principle, default to the most conservative (lowest-risk)
     option and briefly note the tradeoff that was made.

---

### PHASE 5 — README
Create `.claude/skills/README.md` explaining, in plain language:
- What this folder is and why it exists (a persona/skill library modeling a software engineering
  org, for use by Claude Code across projects).
- How auto-trigger works (the 3-signal model).
- How council mode works (adaptive pattern selection + single clean synthesized output — no
  visible role debate in normal operation).
- The list of all generated roles at a glance (name + one-line description each), clearly split
  into **Persona Roles** (research-derived) and **Mandatory Process Skills** (always-present:
  github-operations, codebase-auditor, codebase-cleaner, codebase-namer, codebase-setup,
  documentation-maintainer, logging-standards) so a future reader immediately understands the
  two categories and why they exist.
- **Explicit master-copy notice:** state clearly that this generated folder is the **original
  master copy**, meant to be copied into other projects' `.claude/skills/` directories and
  modified freely there; changes made in a project copy do not and should not sync back to this
  master.
- Folder/file structure overview (where the orchestrator lives, where role skills live, naming
  convention used).

---

### PHASE 6 — Folder & File Structure
Use this exact structure:

```
.claude/skills/
├── README.md
├── _orchestrator/
│   └── SKILL.md
├── github-operations/
│   └── SKILL.md
├── codebase-auditor/
│   └── SKILL.md
├── codebase-cleaner/
│   └── SKILL.md
├── codebase-namer/
│   └── SKILL.md
├── codebase-setup/
│   └── SKILL.md
├── documentation-maintainer/
│   └── SKILL.md
├── logging-standards/
│   └── SKILL.md
├── <persona-role-slug-1>/     (e.g. backend-developer, from Phase 1 research)
│   └── SKILL.md
├── <persona-role-slug-2>/
│   └── SKILL.md
├── ... (one folder per discovered persona role + the 7 mandatory process skills above,
        all flat — no department subfolders)
```

- Keep the structure **flat** (all role folders live directly under `.claude/skills/`) so it
  matches Claude Code's expected skill-discovery convention. Do NOT nest roles inside department
  subfolders.
- You MAY add a `category:` field inside each SKILL.md's frontmatter (e.g., `category: Engineering`,
  `category: Operations`, `category: Quality`, `category: Management`) purely for human readability
  when browsing — this does not change the physical flat structure.
- Use kebab-case slugs for role folder names (e.g., `backend-developer`, `database-developer`,
  `devops-engineer`, `mlops-engineer`, `aiops-engineer`, `api-test-specialist`, `qa-tester`,
  `project-manager`, `deployment-engineer`, `frontend-developer`, `security-engineer`,
  `software-architect`, `sre`, `data-engineer`, `ml-engineer`, etc. — actual final set determined
  by Phase 1 research).
- Every `SKILL.md` should begin with a small frontmatter block (title, category, one-line
  description, trigger keywords) followed by the full characteristic sections from Phase 2.

---

### PHASE 7 — Self-Validation Pass (Mandatory, Lightweight)
Before declaring the task complete, run a final validation pass:
1. Confirm every role listed in the orchestrator's Role Index actually has a corresponding
   `SKILL.md` file at the expected path (no dangling references, no orphan files not indexed).
   Specifically confirm all 7 mandatory Phase 1.5 process skills exist:
   `github-operations`, `codebase-auditor`, `codebase-cleaner`, `codebase-namer`,
   `codebase-setup`, `documentation-maintainer`, `logging-standards` — these must never be
   missing regardless of what Phase 1 research found.
2. Confirm no two roles have trigger-keyword sets so overlapping that routing would be
   consistently ambiguous — if found, resolve by tightening the more specific role's keywords
   (do not delete roles).
3. Confirm every `SKILL.md` contains all 8 required sections from Phase 2 (Identity,
   Responsibilities, Technical Skill Set, Decision Lens, Trigger Signals, Collaboration Behavior,
   Output Style, Anti-Patterns) plus the Stack Detection clause from Phase 3.
4. Confirm `README.md` and `_orchestrator/SKILL.md` both exist and are internally consistent
   with the actual generated role list (no mismatched counts or names).
5. This is a **structural/completeness check**, not a deep content-quality audit — keep it fast.
   Fix any gaps found automatically; do not ask the user, just fix and note what was fixed in a
   short final summary.

---

## FINAL OUTPUT
When done, output a brief summary (not a long report) listing:
- Total number of roles generated
- The file tree created
- Confirmation that the self-validation pass ran and passed (or what was auto-fixed)

Do not ask the user for confirmation at any stage. Do not stop partway to check in. Execute the
full pipeline (Phases 1–7) in one continuous run.
