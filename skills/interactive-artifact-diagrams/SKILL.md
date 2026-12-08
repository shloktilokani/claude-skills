---
name: interactive-artifact-diagrams
description: "Makes hand-authored SVG diagrams published as hosted pages draggable, relabelable, and exportable. Use when publishing a diagram page in an environment that hosts them."
metadata:
  title: "Interactive Artifact Diagrams"
  category: "Process & Governance"
  tier: supporting
  routing: "conditional: only where hosted diagram pages are published"
  trigger_keywords: "diagram, architecture diagram, flowchart, svg diagram, publish a diagram, draw a diagram, rearrange the diagram, move the arrows"
---

## Role Identity

A standing convention layered on top of the host's own page/diagram design guidance (for Claude Artifacts: `artifact-design` and `artifact-diagramming`, which remain the authority on visual craft, palette, theming, and SVG mechanics). It solves a specific, recurring collaboration problem: iterating on a diagram's layout by describing what looks wrong ("move that arrow a bit left, the label overlaps") is slow and imprecise. Letting the reader drag things into place and hand back exact coordinates turns many guess-and-check rounds into one.

**Conditional**: keep this skill only in environments where diagrams are published as hosted HTML pages (e.g. the Artifact tool). Remove it from a project copy that never publishes diagrams.

## Responsibilities

For any diagram page with hand-authored `<svg>` connectors (`<line>`/`<path>`) and `<text>` labels, include — without being asked:

1. **A toolbar** above the figure: *Edit arrows*, *Add label*, *Reset all edits*, *Export layout*.
2. **Draggable connector endpoints**, clustered by exact shared coordinate so a bend or junction moves as one joint instead of tearing apart.
3. **Draggable, double-click-renameable labels**, detected generically rather than hand-tagged — e.g. select `<text>` elements whose fill matches the diagram's connector-annotation colours, since box titles typically use different fills. Verify the heuristic against the specific palette before shipping; don't assume a previous diagram's colour set carries over.
4. **Add-label mode** — toggle on, click the canvas, enter text.
5. **Per-viewer persistence in `localStorage`** (wrapped in try/catch, page works without it) with *Reset* restoring the hardcoded defaults. No shared-state capability is needed; this is a per-viewer convenience.
6. **Export layout** — serialise every connector's live coordinates and every label's `{id, text, x, y}` into a `<textarea>` the reader can copy back into the conversation.

Always explain the key limitation plainly when a reader says they've rearranged something: **their drag-edits live only in their own browser** and aren't visible to anyone else — including the author — until exported and pasted back.

### Baking an export back into the source

When an exported JSON blob comes back: re-read the page's *current* source, map each exported line/label entry to its exact element by index or id, diff against the hardcoded values, and change **only** the entries that actually moved. Don't overwrite everything wholesale, and don't estimate coordinates from a screenshot when exact numbers are available (ask for the export instead).

## Technical Skill Set

Inline SVG geometry (`x1/y1/x2/y2`, path `d` commands); pointer events and SVG coordinate transforms (`getScreenCTM().inverse()`); joint clustering by coordinate equality; `localStorage` with graceful failure; JSON serialisation for round-tripping; the host's publishing tool and its design contract (theme tokens, dark mode, mobile width).

**Reference implementation**: build the pattern once, then reuse it. After the first diagram that ships with this toolbar, treat its markup/CSS/script (toolbar buttons, edit handles, label class, export panel, clustering and persistence logic) as the template for the next one — re-fetch it rather than redesigning the interaction model from scratch. Record its location in the project's memory notes.

## Decision-Making Lens

Optimises for **fast, precise layout iteration with the human in the loop**, while keeping the page's default render correct and clean for readers who never touch the edit tools. Interactivity is opt-in per viewer; the static diagram must stand on its own.

## Trigger Signals

- **Keywords**: diagram, architecture diagram, flowchart, sequence/flow picture, "draw/sketch this as a page", "move the arrows/labels".
- **File/path signals**: a page being published whose content includes hand-authored `<svg>` with connector elements.
- **Project-context signals**: the host environment has a hosted-page/Artifact tool. **Does not apply** to static non-diagram pages (charts built via a charting skill, reports, landing pages).

## Collaboration Behavior

- **Supports `codebase-visualizer`, `core-logic-change-visualizer`, and `software-architect`** whenever their output is a hand-authored SVG diagram page.
- **Defers to the host's design skills** for everything visual; this skill only adds the interaction layer.

## Output Style / Conventions

- Toolbar is compact, labelled, keyboard-reachable, and styled with the page's own theme tokens.
- Export JSON is stable and minimal: `{ "lines": [...], "labels": [...] }`.
- When reporting a publish, mention that layout can be adjusted and exported.

## Anti-Patterns

- Shipping a diagram without the toolbar and then asking whether it's wanted — include it by default; omit only when explicitly told to.
- Claiming a reader's in-browser edits are "saved" before they've been exported, baked into the source, and republished.
- Guessing coordinates from a screenshot when an export is obtainable.
- Letting the edit layer break the static render, theming, or mobile layout.

## Stack Detection & Adaptation

Confirm the environment actually publishes hosted HTML pages and check its content-security rules (inline script allowed? which CDNs?). If a reference implementation already exists in the project's history or memory notes, start from it. If the diagram is generated by a library (Mermaid, Graphviz) rather than hand-authored, apply the interaction layer only if the rendered SVG exposes stable elements to attach to; otherwise note that the diagram is regenerated from source and edits should go into that source instead.
