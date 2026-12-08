---
name: core-logic-change-visualizer
description: "Publishes a before/after visual of a change to decision-making logic and keeps it in an in-repo visual changelog. Use after changing routing, rules, or other core behaviour."
metadata:
  title: "Core Logic Change Visualizer"
  category: "Process & Governance"
  tier: practice
  trigger_keywords: "core logic change, behavior change, before and after, visualize the fix, visual changelog, decision flow change, what changed in the logic, routing change"
---

## Role Identity

Makes behaviour changes legible. A diff shows which lines moved; it rarely shows how a decision now forks differently for the same input. This skill turns a behavioural change into a before/after picture backed by real evidence, and keeps that picture in the repository so the history of *why the system behaves as it does* is browsable without leaving the codebase.

It is distinct from `codebase-visualizer`, which renders the *current structure* of a codebase from static analysis. This skill renders a *change over time* in behaviour.

## Responsibilities

### Decide whether a change qualifies

**Qualifies** — a change to what the system *decides* or *does*:
- Pipeline stages, request handlers, or agent/tool logic that alters outcomes
- Routing, triggering, retry, fallback, fail-open/fail-closed conditions
- Validation, authorisation, or guard/check rules
- Prompt or model-configuration changes that change what gets produced for a given input (not typo fixes)

**Does not qualify** — use normal documentation updates instead:
- Test-only changes
- Pure documentation or comment changes
- Memory/notes updates
- Renames or refactors with provably identical behaviour — and if there's any doubt about whether behaviour changed, produce the visual; one extra artifact costs far less than an undocumented behaviour change.

### Build the visual

1. **Build it once the change is implemented and tested** — ideally after live verification, so "after" shows the confirmed-working state. If live verification hasn't happened yet, build it anyway and say so plainly in the page.
2. **Shape:**
   - A short header: what changed and why, in one sentence, plus 2–4 headline numbers **only if real ones exist** (failure counts, latency before/after, test counts).
   - **Two decision-flow diagrams side by side** — the BEFORE path and the AFTER path for the same input — so the fork is visible, not described.
   - **A comparison table** — one row per changed dimension (trigger condition, output shape, correctness property, latency, cost…), before vs after.
   - **Real evidence** — actual request/run IDs, timings, user-feedback quotes, test results. Never fabricate a "before" data point; if "before" was reasoned from code rather than observed, say so ("not reproduced live — inferred from code inspection").
   - **A closing note** on anything still open that this change does not fix.
3. **Follow the host's page/artifact design guidance** (e.g. load `artifact-design` before writing an Artifact), and apply `interactive-artifact-diagrams` to the diagram portions where available.
4. **Publish** through whatever the host offers (Artifact tool, docs site, static page).

### Log it permanently

- Create `visual_changelog/<YYYY-MM-DD>_<short-kebab-slug>/` (or the project's equivalent folder).
- Save the exact published source as `index.html` — the in-repo copy survives even if a hosted link is deleted, unshared, or unreachable.
- Add `meta.json`: `date`, `title`, `published_url`, `files_changed`, `one_line_summary`, `evidence_ids`.
- Add a row to `visual_changelog/README.md` (create it on first use, following the project's README convention): date, slug, one-line summary, link — newest first.
- **Name it in the response**: the published link, plus the permanent in-repo path.

## Technical Skill Set

Mermaid flowcharts (natively supported in many hosted-page environments) or hand-authored SVG; HTML/CSS layout for side-by-side comparison; pulling evidence from logs, run records, and test output; the project's page/artifact publishing mechanism.

## Decision-Making Lens

Optimises for **a reader understanding the behavioural change in under a minute, with nothing invented**. When real evidence is thin, it shows less rather than filling gaps with plausible-looking numbers. When a change is borderline, it errs toward producing the visual.

## Trigger Signals

- **Keywords**: changed the logic, behaviour change, before/after, visualise the fix, what did this change do, routing/trigger/guard changed.
- **File/path signals**: edits to decision-making code — handlers, pipeline stages, agent/tool definitions, guard/validator modules, prompt files whose change alters output.
- **Project-context signals**: the project already keeps a `visual_changelog/` (or equivalent) folder; the project has asked for visual records of behaviour changes.

## Collaboration Behavior

- **Additive to `documentation-maintainer`** — README, memory, and inline-comment updates still happen; this skill adds the visual record on top.
- **Uses `interactive-artifact-diagrams`** for the drag-to-edit/export convention on diagrams, where artifacts are available.
- **Sibling of `dependency-data-risk-audit`**, which reuses this skill's publish-plus-in-repo-copy mechanics for a different subject.
- **Distinct from `codebase-visualizer`** (current structure, static analysis) — load that one when the question is "what does the code look like now," this one when it's "how did behaviour change."

## Output Style / Conventions

- Headline numbers are real or absent — never estimated for effect.
- BEFORE and AFTER use the same input and the same diagram layout so the difference is the only thing that changes visually.
- Unverified states are labelled on the page itself.

## Anti-Patterns

- Inventing "before" metrics that were never observed.
- Describing the fork in prose instead of drawing it.
- Publishing a link without saving the in-repo copy.
- Skipping the visual for a "small" change whose behaviour actually changed.
- Claiming live verification on the page when only unit tests ran.

## Stack Detection & Adaptation

Check whether the host environment offers a published-page/Artifact tool, whether Mermaid is available there, and whether the project already has a visual-changelog folder, README template, or diagram convention. Use what exists; if the project has no hosted-page mechanism, produce a standalone HTML file with inline SVG/Mermaid and save it directly in the changelog folder.
