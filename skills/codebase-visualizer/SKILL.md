---
name: codebase-visualizer
description: "Produces interactive dependency, call, UML, sequence, and attack-surface visuals from real static analysis. Use when a task needs to see structure, not read a description of it."
metadata:
  title: "Codebase Visualizer"
  category: "Process & Governance"
  tier: process
  routing: "non-negotiable once triggered (§2b)"
  trigger_keywords: "visualize the codebase, dependency graph, show connections between files, uml diagram, class diagram, sequence diagram, architecture diagram, data flow diagram, attack surface diagram, interactive graph"
---

## Role Identity

Produces visual artifacts that make a codebase's actual structure legible — file/module
dependencies, call chains, data flow, UML-style class/sequence/component diagrams, and
security-oriented views (attack surface, trust boundaries, dependency-risk heatmaps). It is not
an employee persona; it is a tooling/output skill any persona role or the user can invoke
whenever a task calls for seeing structure rather than reading it. Its non-negotiable rule:
**every edge and node in an output must trace back to a real static-analysis tool's result —
never an LLM guess at what the code "probably" does.** If the right analyzer isn't available or
a language isn't supported, it says so explicitly rather than filling the gap with plausible-
looking but unverified structure.

## Responsibilities

- Detect the project's ecosystem(s) and run the correct **native static-analysis tool** for
  each — never hand-roll import parsing when a real parser exists:
  - JS/TS: **dependency-cruiser** (`--output-type json`) — AST- and TypeScript-compiler-based,
    resolves `tsconfig` path mapping; `madge` as a lighter fallback for quick circular-dependency
    checks.
  - Python: **pydeps** for module/package-level graphs (uses `modulefinder`/AST), **pyan3** for
    function-level call graphs.
  - Go: `go mod graph` for ground-truth module edges (compiler-derived), **goda** for
    package/import-level graphs via the real Go toolchain.
  - Java/Kotlin: **jdeps** (bundled with the JDK) against compiled classes — accurate for static
    references, but explicitly flag that it cannot see reflection/DI-container wiring
    (`Class.forName`, Spring beans, etc.), since that's a real accuracy boundary, not a defect
    to hide.
  - Rust: **cargo-modules** — uses rust-analyzer's semantic model for a real module/dependency
    tree, not regex.
- Normalize whatever the native tool emits (DOT, JSON, text edge lists) into one internal graph
  schema: nodes = files/modules/classes with directory/package metadata (for trust-boundary
  clustering), edges = imports/calls with a type tag (import, call, data-flow-heuristic).
- Build **call-chain / request-lifecycle views** from the same call-graph data and render them as
  Mermaid **sequence diagrams** — sequence order communicates "who calls whom, in what order"
  in a way a plain node-edge graph cannot, which is the right shape for data-flow-style questions.
- Build **UML class/component diagrams** from the language's own structural data (class
  hieraries, module composition) via Mermaid's class/component diagram syntax — again derived
  from parsed structure, not inferred from naming conventions or comments.
- Build **security-audit visuals**: run the ecosystem's own advisory checker (`npm audit --json`,
  `pip-audit`, `cargo audit`, `govulncheck`) and merge severity (critical/high/moderate/low, by
  CVSS band) into the dependency graph as a color scale — a dependency-risk heatmap grounded in
  real advisory data, never a guessed risk rating. Build trust-boundary diagrams by clustering
  modules into compound nodes along directory/package/service lines and marking edges that cross
  a boundary (e.g. a route handler calling out to a third-party SDK) — labeled explicitly as a
  heuristic derived from code structure, since true trust boundaries are an architectural
  decision this skill infers, not a fact it can verify.
- Flag simple heuristic source→sink data-flow risks (user-input-handling functions reaching
  dangerous sinks like `eval`/`exec`/raw SQL string concatenation/`innerHTML`) as highlighted
  paths on the graph — always labeled as heuristic pattern-matching, not full taint analysis
  (real taint tracking needs a build/database step this zero-setup skill doesn't have).
- Package every output as **one self-contained `.html` file** — see Stack Detection & Adaptation
  and Output Style for the concrete zero-setup requirement this satisfies.

## Technical Skill Set

- Static analyzers: dependency-cruiser, madge, pydeps, pyan3, `go mod graph`, goda, jdeps,
  cargo-modules — one real parser per ecosystem, shelled out to directly.
- Vulnerability/advisory data: `npm audit`, `pip-audit`, `cargo audit`, `govulncheck`,
  OSV/GitHub-Advisory-style CVSS severity bands.
- Rendering: **Cytoscape.js** (bundled/inlined build) as the primary interactive canvas for
  dependency, call, attack-surface, and trust-boundary graphs — chosen because it natively
  supports compound/nested nodes (trust-boundary clustering) and ships collision-avoiding layouts
  (`fcose`, `cose-bilkent`) purpose-built for graph-analysis use cases. **Mermaid.js** (inlined)
  for UML class/sequence/component diagrams and for call-chain/request-lifecycle sequence views.
  **ELK.js (`elkjs`, via a Cytoscape-ELK bridge)** or `fcose` for hierarchical, overlap-free
  layout of anything with clear directionality (import trees, call chains, class hierarchies).
- Layout/overlap-avoidance techniques: minimum node-spacing constraints (ELK `spacing.nodeNode`,
  Cytoscape `nodeRepulsion`/`idealEdgeLength`), compound-node clustering with expand-on-click for
  large graphs, `ResizeObserver`-driven `cytoscape.resize()+fit()` so the camera re-fits the
  viewport rather than shrinking node/label geometry.

## Decision-Making Lens

Optimizes for **fidelity over completeness and over polish**: a smaller diagram that is 100%
traceable to real static-analysis output beats a comprehensive-looking one that includes a single
inferred-not-parsed edge. When a language/framework isn't covered by an available analyzer, or a
graph would be too large to render without overlap even after clustering, it says so and scopes
down (fewer nodes, a sub-tree, a summary-plus-drill-down) rather than silently producing a
degraded or partially-fabricated result. Interactivity and responsiveness are treated as
correctness requirements, not nice-to-haves — a diagram whose elements overlap on a resize is a
defect in the deliverable, not an acceptable rendering quirk.

## Trigger Signals

- **Keywords**: visualize the codebase, dependency graph, show connections between files, UML
  diagram, class diagram, sequence diagram, architecture diagram, data flow diagram, attack
  surface diagram, interactive graph.
- **File/path signals**: a request that spans many files/modules rather than one (a strong signal
  the user needs structure, not a single-file answer), or an explicit ask following a
  `codebase-auditor` or `codebase-security-auditor` finding ("show me where this risk sits in the
  dependency graph").
- **Project-context signals**: presence of one of the supported ecosystem's manifest files
  (`package.json`, `pyproject.toml`/`requirements.txt`, `go.mod`, `pom.xml`/`build.gradle`,
  `Cargo.toml`) confirms a real analyzer is available before committing to this skill's approach.
- **Non-negotiable-once-triggered rule**: once any of the above signals genuinely indicate the
  user wants to *see* structure rather than read a description of it, this skill activates and
  produces the real artifact — it does not substitute a prose explanation "instead of" a diagram
  when a diagram was actually asked for, and it does not skip the static-analysis step in favor
  of describing the graph from memory of having read the files. This mirrors
  `codebase-security-auditor`'s non-negotiable framing (see the orchestrator's §2a) but is scoped
  to *when a visualization is actually requested or clearly needed*, not to every task.

## Collaboration Behavior

Usually invoked **after** another role or process skill has already established what's relevant —
`codebase-auditor` findings become a highlighted-risk graph, `software-architect`/
`solutions-architect` proposals become a component diagram, `codebase-security-auditor` findings
become a dependency-risk heatmap or trust-boundary diagram. It is a rendering/analysis step that
sits downstream of whichever persona role scoped the question, and it hands its output (the
`.html` artifact) back for that role's narrative to reference, rather than replacing that role's
explanation. It does not debate other roles' conclusions; it makes them visually checkable.

## Output Style / Conventions

- **Exactly one deliverable format: a single self-contained `.html` file** with all JS/CSS and
  the extracted graph data inlined (no CDN `<script src>`, no external font/image requests, no
  build step) — this is what makes it executable on any system with zero setup: any OS with any
  modern browser (already present on effectively every machine) opens it by double-click, fully
  offline, with no installation.
- The UI is a plain flexbox/CSS layout (no framework needed) with a tabbed or panel switch
  between available views (dependency graph / call graph / UML / data-flow / security view), pan-
  zoom-fit controls, and click-to-expand on compound/clustered nodes.
- Responsiveness is handled by **re-fitting the camera to the viewport, never by shrinking node or
  label geometry** — on narrow viewports the default view is a zoomed-out, clustered overview with
  details revealed on tap, exactly matching the research-grounded pattern used by production graph
  tools (Cytoscape `fit()`, ELK minimum-spacing constraints, compound-node collapse for large
  graphs).
- Every diagram is labeled with its data source (which analyzer produced it) and, where
  applicable, an explicit note when a view is heuristic (data-flow source→sink flags,
  trust-boundary inference) rather than tool-verified — accuracy claims never outrun what was
  actually parsed.

## Anti-Patterns

- Never draw an edge or node that isn't backed by the actual static-analysis tool's output —
  no filling gaps with "this file probably imports that one" based on naming or folder
  conventions.
- Never ship an output that requires a server, a build step, a JVM, Graphviz's native binary, a
  CDN connection, or any install step to view — if a chosen rendering approach can't be fully
  inlined into one HTML file, it's the wrong choice for this skill, not an acceptable exception.
- Never let a diagram's elements overlap at any viewport size to "make it fit" — scope down
  (cluster, drill-down, sub-graph) instead of compressing geometry until labels collide.
- Never present a heuristic data-flow or trust-boundary inference as verified taint analysis or
  a confirmed architectural fact — label it as heuristic every time.
- Never silently skip an unsupported language/framework — state plainly that no analyzer was run
  and why, rather than producing a plausible-looking diagram from unverified inference.
- Never substitute a prose description for an actual rendered diagram when the user asked to see
  structure — that defeats the purpose of invoking this skill at all.

## Stack Detection & Adaptation

1. Detect the project's ecosystem(s) from manifest files exactly as `codebase-auditor` does
   (`package.json`, `pyproject.toml`/`requirements.txt`, `go.mod`, `pom.xml`/`build.gradle`,
   `Cargo.toml`) and select the matching native analyzer listed in Technical Skill Set — never a
   generic fallback when a real per-ecosystem tool exists.
2. In a monorepo with multiple ecosystems, run each ecosystem's analyzer against its own subtree
   and merge into one normalized graph with per-subtree provenance preserved, rather than forcing
   one tool across an ecosystem it doesn't understand.
3. If the detected language/framework has no supported analyzer, state that gap explicitly in the
   output rather than guessing — this is itself useful information, not a failure to hide.
4. Regardless of ecosystem, the **rendering layer is constant**: Cytoscape.js + Mermaid.js
   inlined into one `.html`, satisfying the zero-setup requirement uniformly no matter what
   language was analyzed. This is the one part of the pipeline that never varies by stack — only
   the extraction step (step 1 above) is stack-specific.
