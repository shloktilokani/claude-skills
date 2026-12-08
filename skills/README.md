# Skill index

The master copy of every skill in this library. Each folder is one skill in the open
[Agent Skills](https://agentskills.io/specification) format: a `SKILL.md` with frontmatter, plus
optional `references/`, `scripts/`, and `templates/`.

<!-- generated:counts:begin -->
**72 skills:** 1 meta, 2 agent constitution, 15 mandatory process skills, 27 persona roles, 19 practice skills, 4 supporting skills, 4 cloud provider: gcp.
<!-- generated:counts:end -->

- **Install or update a project:** see [`docs/INSTALL.md`](../docs/INSTALL.md).
- **Tailor a skill in a project:** see [`docs/TAILORING.md`](../docs/TAILORING.md).
- **Add or change a skill here:** see [`docs/MAINTAINING.md`](../docs/MAINTAINING.md).
- **Routing and council mode:** [`_orchestrator/SKILL.md`](_orchestrator/SKILL.md) is the brain map
  every agent consults first.

Everything between the `generated` markers in this file is written by `python tools/skillpack build`
from each skill's frontmatter. Do not edit those regions by hand.

## Skills by tier

<!-- generated:skill-index:begin -->
### Meta (1)

Routing itself. Consult first on every non-trivial task.

| Skill | Category | What it does |
|---|---|---|
| [Orchestrator](_orchestrator/SKILL.md) | Meta | Routing and council-mode brain map for this skills library. |

### Agent Constitution (2)

How any routed role works: investigation, verification, permission tiers. Always consulted; never a competing voice in council mode.

| Skill | Category | What it does |
|---|---|---|
| [Agent Operating Principles](agent-operating-principles/SKILL.md) | Meta | The agent's working constitution: ordered principles, the observe-hypothesise-test-record loop, debugging protocol, recon checklist, gated phases. |
| [Agent Verification and Guardrails](agent-verification-and-guardrails/SKILL.md) | Meta | Verification protocol, adversarial self-review, Green/Amber/Red/Black permission tiers, escalation triggers, agent failure modes. |

### Mandatory Process Skills (15)

Govern how work is done across any codebase rather than modelling a job. Keep them in every project copy; never remove or weaken `codebase-security-auditor`.

| Skill | Category | What it does |
|---|---|---|
| [API Contract Checker](api-contract-checker/SKILL.md) | Process & Governance | Diffs an API contract (OpenAPI, GraphQL, protobuf) against the production baseline and blocks unacknowledged breaking changes. |
| [Codebase Auditor](codebase-auditor/SKILL.md) | Process & Governance | Reviews existing code for quality, security, and architecture issues and reports findings without changing code. |
| [Codebase Cleaner](codebase-cleaner/SKILL.md) | Process & Governance | Reversible cleanup of dead code, unused dependencies, and duplication, based on audit findings or a direct request. |
| [Codebase Namer](codebase-namer/SKILL.md) | Process & Governance | Enforces consistent, descriptive names for variables, functions, files, schema, routes, and env vars. |
| [Codebase Security Auditor](codebase-security-auditor/SKILL.md) | Process & Governance | Always-on guard that keeps secrets, credentials, PII, and proprietary code on the local machine. |
| [Codebase Setup](codebase-setup/SKILL.md) | Process & Governance | Scaffolds projects and modules with current idiomatic structure for the detected stack, and treats changes to an existing setup as confirm-first. |
| [Codebase Visualizer](codebase-visualizer/SKILL.md) | Process & Governance | Produces interactive dependency, call, UML, sequence, and attack-surface visuals from real static analysis. |
| [Dependency Upgrade Manager](dependency-upgrade-manager/SKILL.md) | Process & Governance | Performs dependency upgrades, including major-version breaking-change migrations, with live verification. |
| [Documentation Maintainer](documentation-maintainer/SKILL.md) | Process & Governance | Keeps docs and persistent project memory (.ai/ notes, folder READMEs, why-comments) current so context survives sessions. |
| [GCP Skill Builder](gcp-skill-builder/SKILL.md) | Process & Governance | Generates a new conformant GCP-service skill on demand when a task needs one the library lacks. |
| [GitHub Operations](github-operations/SKILL.md) | Process & Governance | Git and GitHub governance: branching, PR conventions, branch protection, conflict handling, and the project's attribution policy. |
| [License Compliance Checker](license-compliance-checker/SKILL.md) | Process & Governance | Scans the full dependency tree for current license data and flags copyleft, conflicting, or missing licenses for human judgement. |
| [Logging Standards](logging-standards/SKILL.md) | Process & Governance | Ensures meaningful, safe, correctly levelled logging and request tracing without leaking sensitive data. |
| [Onboarding Guide Generator](onboarding-guide-generator/SKILL.md) | Process & Governance | Creates and keeps verified the guide that takes a new contributor from zero to a working environment and first contribution. |
| [System Analysis & Testing Expert](system-analysis-testing-expert/SKILL.md) | Process & Governance | Heavyweight adversarial multi-pass audit of a whole repository, from architecture to production readiness, with a findings report and roadmap. |

### Persona Roles (27)

Model one engineering job's perspective, derived from job postings, published org structures, and frameworks (SFIA, ISTQB, Google SRE). Loaded by 2-of-3 routing.

| Skill | Category | What it does |
|---|---|---|
| [Accessibility Specialist](accessibility-specialist/SKILL.md) | Quality | Audits and fixes UI for WCAG conformance and real assistive-technology use. |
| [AIOps Engineer](aiops-engineer/SKILL.md) | Operations | Applies ML to operations telemetry to correlate signals, cut alert noise, and automate remediation safely. |
| [API Test Specialist](api-test-specialist/SKILL.md) | Quality | Designs and runs protocol-level API test suites: contract, schema, security, performance, regression. |
| [Backend Developer](backend-developer/SKILL.md) | Engineering | Builds and hardens server-side services, APIs, and data access that stay correct, secure, and fast under load. |
| [Compliance / Privacy Engineer](compliance-privacy-engineer/SKILL.md) | Engineering | Implements GDPR/CCPA/HIPAA/SOC2-style obligations as enforced code and data handling. |
| [Data Engineer](data-engineer/SKILL.md) | Data-ML | Builds and operates data pipelines, warehouses, and lakes for downstream analytics and ML. |
| [Data Scientist](data-scientist/SKILL.md) | Data-ML | Analyses data, designs experiments, and builds statistical models that yield validated insight. |
| [Database Engineer / DBA](database-engineer-dba/SKILL.md) | Engineering | Designs schemas and tunes queries while owning backup, security, and performance of production databases. |
| [DevOps Engineer](devops-engineer/SKILL.md) | Operations | Builds and operates CI/CD pipelines, infrastructure as code, and release automation. |
| [Frontend Developer](frontend-developer/SKILL.md) | Engineering | Builds responsive, accessible, fast client-side interfaces that match the design and integrate cleanly with APIs. |
| [Full-Stack / Software Engineer](fullstack-software-engineer/SKILL.md) | Engineering | Default engineering role for shipping features end to end across UI, server, and data layers. |
| [Machine Learning Engineer](ml-engineer/SKILL.md) | Data-ML | Productionises ML models as reliable low-latency inference systems. |
| [MLOps Engineer](mlops-engineer/SKILL.md) | Data-ML | Builds the pipeline that carries models from experiment to production and keeps them healthy. |
| [Mobile Developer](mobile-developer/SKILL.md) | Engineering | Builds and ships native and cross-platform mobile apps, verifying the current toolchain instead of assuming one. |
| [Performance Engineer](performance-engineer/SKILL.md) | Quality | Load, stress, and soak testing, real profiling, cost per request, and regression detection before release. |
| [Platform Engineer](platform-engineer/SKILL.md) | Operations | Treats the internal developer platform as a product: golden paths and self-service infrastructure. |
| [QA / Test Engineer](qa-test-engineer/SKILL.md) | Quality | Test planning, exploratory and regression testing, UI automation, and defect triage using ISTQB-aligned design. |
| [Release Manager](release-manager/SKILL.md) | Management | Owns the release process: versioning, release scope, branching and cadence, go/no-go. |
| [Security / AppSec Engineer](security-appsec-engineer/SKILL.md) | Engineering | SDLC-embedded AppSec: threat models, SAST/DAST/SCA, secure review, OWASP checklists, security-posture tests. |
| [Site Reliability Engineer (SRE)](site-reliability-engineer/SKILL.md) | Operations | Applies SRE practice (SLOs, error budgets, incident response, toil reduction) to keep production reliable. |
| [Software Architect](software-architect/SKILL.md) | Engineering | Owns one system's internal structure: module boundaries, patterns, and standards. |
| [Solutions Architect](solutions-architect/SKILL.md) | Engineering/Management | Turns business requirements into end-to-end solutions across systems, vendors, and stakeholders. |
| [Technical Delivery Manager](technical-delivery-manager/SKILL.md) | Management | Plans, tracks, and de-risks engineering execution: sprints, milestones, dependencies, stakeholder updates. |
| [Technical Product Manager](technical-product-manager/SKILL.md) | Management | Owns roadmap, requirements, and prioritisation, turning need and data into buildable specs. |
| [Technical Support Engineer](technical-support-engineer/SKILL.md) | Operations | Diagnoses customer-reported issues, separates bug from config from user error, and escalates with reproducible detail. |
| [Technical Writer](technical-writer/SKILL.md) | Quality | Produces user manuals, API docs, and release notes that match shipped behaviour and their audience. |
| [Test Automation Engineer](test-automation-engineer/SKILL.md) | Quality | Drives real end-to-end test sessions against web, CLI, desktop, or API targets and records reproducible results. |

### Practice Skills (19)

Focused disciplines and procedures that apply only when the task shape matches (standard 2-of-3 routing unless the routing note says otherwise). Delete the ones a project never needs.

| Skill | Category | What it does |
|---|---|---|
| [Chaos & Resilience Engineering](chaos-resilience-engineering/SKILL.md) | Operations | Designs and runs controlled failure experiments (steady-state hypothesis, blast radius, abort criteria, rollback) and turns findings into tests and backstops,… |
| [Commit Message Drafter](commit-message-drafter/SKILL.md) | Process & Governance | Slash command that inspects pending changes with read-only git and drafts a commit message from the real diff. |
| [Core Logic Change Visualizer](core-logic-change-visualizer/SKILL.md) | Process & Governance | Publishes a before/after visual of a change to decision-making logic and keeps it in an in-repo visual changelog. |
| [Data Presentation Standards](data-presentation-standards/SKILL.md) | Engineering | Rules for apps that answer with data: chart vs table vs text, table formats, number formatting, summary prose, chart design, with code backstops. |
| [Data Source Onboarding](data-source-onboarding/SKILL.md) | Data-ML | Evidence-first procedure to onboard a database table into an app's metadata or semantic layer: live DDL, relationship hunting, profiling, PII-safe checks, a ha… |
| [Database Migrations](database-migrations/SKILL.md) | Engineering | Writes and runs schema and data migrations safely: expand/backfill/switch/contract, idempotent DDL, a recorded reverse. |
| [Dependency Data-Risk Audit](dependency-data-risk-audit/SKILL.md) | Process & Governance | Vets every new dependency (package, CLI, extension, MCP server, CDN, API) for data leakage and training-on-data risk, with evidence and a verdict. |
| [Deployment Strategy](deployment-strategy/SKILL.md) | Operations | Chooses how a change reaches production: cheapest-first gates, build once promote everywhere, rollout pattern, feature-flag lifecycle. |
| [LLM Application Architecture](llm-application-architecture/SKILL.md) | Data-ML | Structural rules for LLM pipelines and multi-agent systems: deterministic security flow, data by reference, a response stage that always runs, parity-gated mig… |
| [LLM Model Evaluation](llm-model-evaluation/SKILL.md) | Data-ML | Repeatable A/B procedure for a candidate LLM against the current one: golden set, repeated trials, rubric scoring, real token cost, clean revert. |
| [Low-Vision Dashboard Design](low-vision-dashboard-design/SKILL.md) | Engineering | Makes dashboards, charts, KPI cards and tables readable for low vision and colour-vision deficiency through structure, not colour: 2px outlines, bold figures,… |
| [Persona-Driven UI Testing](persona-ui-testing/SKILL.md) | Quality | SOP for testing a user-facing app, especially conversational UIs, through its real UI with simulated personas, screenshots, payload checks, and human review. |
| [PR Description Drafter](pr-description-drafter/SKILL.md) | Process & Governance | Slash command that compares two branches with read-only git, optionally gates on tests, and drafts a PR title and description. |
| [Prompt & Context Design](prompt-and-context-design/SKILL.md) | Data-ML | How to author what an LLM stage sees: prompts rendered from metadata, verbatim rule ports with parity tests, live-data entity lookups, input normalisation. |
| [Requirements Engineering](requirements-engineering/SKILL.md) | Process & Governance | The requirement-clarity gate before implementation: ambiguity detection, EARS, acceptance criteria, NFRs, disciplined questions, spec and plan templates. |
| [Safe Database Access](safe-database-access/SKILL.md) | Engineering | Lets an agent query and change a database only through reviewed wrapper scripts: read-only validation, tunnel identity check, in-memory credentials, ask-gated… |
| [Secrets & Config Hygiene](secrets-and-config-hygiene/SKILL.md) | Process & Governance | Keeps config and secrets on one typed path: required-with-no-default secrets, platform references, loud failure, no stray env reads. |
| [Strict CSP Frontend](csp-strict-frontend/SKILL.md) | Engineering | Rules and a lint script for screens that run under a strict Content-Security-Policy: no inline handlers or style attributes, nonces on inline scripts, each han… |
| [Testing Strategy](testing-strategy/SKILL.md) | Quality | Decides what testing a change needs, in what order, and when it is done: pyramid, test ladder, mutation testing, test doubles, flaky-test protocol. |

### Supporting Skills (4)

Deep references for one specific tool or add-on that other skills delegate to. Conditional: keep one only if the project actually uses that tool.

| Skill | Category | What it does |
|---|---|---|
| [Agent Browser](agent-browser/SKILL.md) | Process & Governance | Browser automation CLI for AI agents. |
| [Interactive Artifact Diagrams](interactive-artifact-diagrams/SKILL.md) | Process & Governance | Makes hand-authored SVG diagrams published as hosted pages draggable, relabelable, and exportable. |
| [Playwright](playwright/SKILL.md) | Quality | Deep reference for the Playwright test framework: locators, auto-waiting, fixtures, config, tracing, mocking, API/component tests, CI. |
| [Ponytail (minimal-change mode)](ponytail/SKILL.md) | Process & Governance | Lazy senior dev mode: the smallest change that fully solves the task, and a reply a busy human understands in one read. |

### Cloud Provider: GCP (4)

Grows on demand through `gcp-skill-builder`; never pre-built for services nobody uses. Delete the ones a project does not touch.

| Skill | Category | What it does |
|---|---|---|
| [GCP App Engine Standard Environment](gcp-app-engine-standard/SKILL.md) | Cloud Provider – GCP | Building, running, and deploying on Google App Engine standard: plugins, descriptors, dev server pitfalls, runtime detection, scaling. |
| [GCP Cloud Run](gcp-cloud-run/SKILL.md) | Cloud Provider – GCP | Shipping and operating services on Google Cloud Run: service spec, secrets, Cloud SQL wiring, scaling, the build-and-publish pipeline, revision failures. |
| [GCP Cloud SQL](gcp-cloud-sql/SKILL.md) | Cloud Provider – GCP | Connecting services to Google Cloud SQL safely: connector choice per platform, pool sizing, cross-project IAM, per-environment instances. |
| [GCP Secret Manager](gcp-secret-manager/SKILL.md) | Cloud Provider – GCP | Storing, fetching, and IAM-gating secrets with Google Secret Manager: one fetch helper, ADC, accessor roles, cross-project access, test bypass. |
<!-- generated:skill-index:end -->
