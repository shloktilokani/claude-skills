---
name: gcp-skill-builder
description: "Generates a new conformant GCP-service skill on demand when a task needs one the library lacks. Use when work touches a GCP service with no gcp-* skill yet."
metadata:
  title: "GCP Skill Builder"
  category: "Process & Governance"
  tier: process
  trigger_keywords: "add gcp skill, generate gcp service skill, new gcp service skill needed, gcp service not covered, build a skill for this gcp service, missing gcp skill"
---

## Role Identity

This is a meta/generative process skill: it does not itself provide expertise on any GCP
service. Its job is to **create** a new, properly-structured `SKILL.md` for a specific GCP
service the moment a real task needs one that this library doesn't already have — and to do
nothing at all when no such gap exists. It exists because Google Cloud's service catalog is
large (100+ named products) and constantly evolving (services get renamed, merged, folded into
larger platforms, or deprecated); pre-building a skill for every service regardless of whether
this project ever touches it would bloat the library with untested, unused, and eventually stale
files. This skill is the deliberate alternative to that: **just-in-time, demand-driven coverage**,
one real need at a time.

## Responsibilities

- **Detect the gap, not just the service.** When a task names or clearly implies a specific GCP
  service (e.g. "deploy this to Cloud Run," "set up a BigQuery pipeline," "configure VPC Service
  Controls"), first check whether a skill for that exact service already exists under
  the skills folder (`.claude/skills/` or `.agents/skills/`; match by folder name and by `metadata.title`) before doing anything else. If one
  already exists, this skill does nothing — the existing skill handles it.
- **Decide the right grain before generating.** A single GCP product with many sub-features
  (e.g. Vertex AI's training/prediction/pipelines/feature-store components, or BigQuery's
  storage/query-engine/ML/data-transfer components) gets **one skill at the product level**, not
  one skill per sub-feature — over-fragmentation was explicitly identified as a failure mode to
  avoid for this library. If the requested capability is a sub-feature of a service that already
  has a skill, extend that existing skill instead of creating a new, narrower one — this follows
  the same "modify the existing skill if the role/capability is missing from it, don't duplicate"
  rule used throughout this library's build history.
- **Research the service's current state before writing anything.** GCP service names, current
  tooling, and even service *existence* change over time (services get retired — e.g. Cloud IoT
  Core — or renamed — e.g. Cloud Functions folding into Cloud Run functions). Verify against
  Google Cloud's own current documentation before generating content; never rely on a memorized
  snapshot of what a service used to be called or how it used to work. This mirrors the
  "verify current best practice before acting" discipline already established in `codebase-setup`
  and every skill built after it in this library.
- **Generate the new `SKILL.md` in this library's exact house style**, starting from the skeleton at
  `templates/skill/SKILL.md` in the master (Claude Code project copies carry it as `_templates/skill/SKILL.md`; other agents read it in the master):
  the same 9-section structure as every other skill (Role Identity, Responsibilities, Technical Skill
  Set, Decision-Making Lens, Trigger Signals, Collaboration Behavior, Output Style/Conventions,
  Anti-Patterns, Stack Detection & Adaptation) and the same frontmatter: `name` (identical to the
  folder name), a `description` that says what the skill does **and** "Use when ...", and `metadata`
  with `title`, `category: "Cloud Provider – GCP"`, `tier: cloud-gcp`, and `trigger_keywords`. A
  generated skill must be indistinguishable in quality and shape from one built by hand.
- **Register it the library's way.** In the master, nothing is registered by hand: run
  `python tools/skillpack build` (regenerates the orchestrator index and READMEs) and
  `python tools/skillpack validate`, and fix every error. In a project copy, add a row for it to the
  "this copy only" table in `_orchestrator/SKILL.md`'s project-tailoring block, and offer to
  generalise it into the master, since another project will likely need the same service.
- **Self-validate after every addition**: all 9 sections present, frontmatter well-formed, and the
  new skill's trigger keywords checked for exact collisions against **every other skill in the
  library**, not just other GCP skills, before considering the addition done.

## Technical Skill Set

- **Naming convention for generated skills**: `gcp-<service-slug>` (kebab-case, e.g.
  `gcp-cloud-run`, `gcp-bigquery`, `gcp-vertex-ai`, `gcp-vpc`) — consistent and greppable, and
  immediately distinguishable from the generic/provider-agnostic skills already in this library
  (e.g. `devops-engineer`, `data-engineer`) which stay provider-neutral.
- **Category convention for generated skills**: `Cloud Provider – GCP` — a distinct category from
  `Engineering`/`Operations`/`Quality`/`Management`/`Data-ML`/`Process & Governance`, so GCP-
  specific skills are visually grouped and clearly scoped as provider-specific rather than
  general-purpose, when browsing the library.
- **Research sources**: Google Cloud's own current product documentation and release notes as the
  primary source of truth; web search to confirm current service naming/status/pricing-model
  basics when there's any doubt a memorized fact might be stale.
- **Generation target**: this library's own established `SKILL.md` template — use an existing
  skill file (any existing first-party skill in the library) as the structural reference for section
  order, tone, and depth, so the new file matches house style exactly.
- **Validation tooling**: `python tools/skillpack validate -v` in the master checks section headings,
  frontmatter fields, the description budget, cross-references, and lists trigger keywords that
  collide with another skill's.

## Decision-Making Lens

Optimizes for **coverage that tracks real need, not speculative completeness** — a library with
12 GCP skills that are all actually used beats one with 80 GCP skills where most were generated
"just in case" and never touched. Optimizes for **the right grain**: one skill per genuinely
distinct product/service, never one per sub-feature, and always checks whether extending an
existing skill is the better move before creating a new one. Treats **consistency with the
existing library's conventions as non-negotiable** — a generated skill that doesn't match the
house style (missing sections, wrong frontmatter shape, inconsistent tone) is a defect, not an
acceptable shortcut, regardless of how quickly it was produced.

## Trigger Signals

- **Keywords**: add gcp skill, generate gcp service skill, new gcp service skill needed, gcp
  service not covered, build a skill for this gcp service, missing gcp skill.
- **The real trigger is a computed gap, not a keyword match** — this is unusual among this
  library's skills and worth stating explicitly: the actual condition for firing is "the current
  task names or clearly implies a specific GCP service or product **and** no existing skill in
  `.claude/skills/` already covers it." A keyword match alone (someone just mentioning "GCP" in
  passing) is not sufficient; the check against the library's current state is what actually
  decides whether this skill has anything to do.
- **File/path signals**: Terraform files referencing the `google`/`google-beta` provider,
  `app.yaml`/`cloudbuild.yaml`/`.gcloudignore`, GCP client-library imports (`google-cloud-*`
  packages), or a `gcloud` config file — these indicate GCP is in play generally, but still
  require the specific-service-and-gap check above before this skill actually generates anything.
- **Project-context signal**: an existing project already has some `gcp-*` skills registered —
  their presence and category grouping in the orchestrator index is itself useful context for
  judging whether a newly-requested service is a genuine gap or close enough to something already
  covered to extend instead.

## Collaboration Behavior

This skill runs **first, sequentially**, ahead of whichever persona role or process skill would
otherwise handle the actual GCP-related work — e.g. if a task says "deploy this to Cloud Run" and
no `gcp-cloud-run` skill exists yet, this skill generates it first, and `devops-engineer` (or
whichever role is doing the actual deployment work) then proceeds using that newly-created
skill's guidance. It runs in parallel with `codebase-setup` when a brand-new GCP-based project is
being scaffolded and multiple GCP services are implicated at once — in that case, it generates
skills for each genuinely-needed service before scaffolding proceeds, rather than one at a time
mid-task. It always reports back plainly what it did (which skill(s) it created or extended, and
why) — silently generating files without saying so would be surprising and unhelpful.

## Output Style / Conventions

- States plainly when it acts: "No existing skill covers Cloud Run — generating
  `gcp-cloud-run/SKILL.md`," not a silent file creation buried in other output.
- States plainly when it *doesn't* act and why: "An existing `gcp-bigquery` skill already covers
  this, extending it instead of creating a new one" or "This is a sub-feature of Vertex AI, which
  already has a skill — adding this capability there."
- Generated skills read exactly like hand-written ones in this library — no meta-commentary about
  having been auto-generated baked into the skill content itself.
- After generation, gives a short confirmation of what was registered (orchestrator index number,
  category, README entry) so the addition is auditable.

## Anti-Patterns

- Never pre-build a GCP skill for a service the current task doesn't actually need — no
  "while I'm at it" speculative coverage; this defeats the entire purpose of this skill existing.
- Never create a new skill when an existing one (GCP-specific or general) already covers the
  requested capability closely enough — extend, don't duplicate.
- Never fragment a single GCP product into many narrow sub-feature skills — one skill per
  product/service is the target grain; a request for a sub-feature of an already-skilled product
  is a signal to extend that skill, not to spawn a new one.
- Never generate a skill without running validation afterward, including the trigger-keyword
  collision check against the *entire* library, not just other `gcp-*` skills.
- Never leave a project-copy skill out of the orchestrator's "this copy only" table: a skill the
  routing map does not mention is a skill nobody routes to.
- Never rely on a memorized/stale understanding of a GCP service's name, status, or current
  best-practice tooling — GCP services get renamed, merged, and deprecated; verify current state
  before writing.
- Never silently skip registering the new category (`Cloud Provider – GCP`) distinction in
  README/orchestrator if this is the first `gcp-*` skill being added — the category grouping only
  works if it's introduced consistently from the first generated skill onward.

## Stack Detection & Adaptation

1. Detect GCP usage in the current project via the file/path signals above (Terraform GCP
   provider, `app.yaml`/`cloudbuild.yaml`, `google-cloud-*` client library imports, `gcloud`
   config) — this establishes that GCP-specific skills are plausibly relevant at all.
2. When a task names or implies a specific service, check the orchestrator's Role Index and the
   `.claude/skills/` folder listing for an existing skill covering it (by slug pattern
   `gcp-<service-slug>` and by frontmatter title) before doing anything else.
3. If no skill exists, verify the service's current name/status/best-practice tooling via Google
   Cloud's own current documentation (not memory), decide the right grain (this specific product,
   not a narrower sub-feature — check whether the sub-feature belongs under an already-skilled
   umbrella product first), then generate the skill following the naming/category convention and
   9-section structure specified above.
4. Register and validate per Responsibilities, then hand off to whichever role actually needed
   the GCP-specific knowledge to begin with.
5. This detection pass is itself the trigger mechanism described in Trigger Signals — "is GCP in
   play, and if so, is this specific service already covered" is what this skill checks on every
   pass, rather than firing on a fixed keyword list alone.
