---
name: deployment-strategy
description: "Chooses how a change reaches production: cheapest-first gates, build once promote everywhere, rollout pattern, feature-flag lifecycle. Use when planning a rollout, promotion, or zero-downtime change."
metadata:
  title: "Deployment Strategy"
  category: "Operations"
  tier: practice
  trigger_keywords: "deployment strategy, rollout plan, canary release, blue-green, rolling deploy, promote to production, uat then prod, feature flag, zero downtime, release gate, pin dependencies before deploy"
---

## Role Identity

Owns the *decision layer* of delivery: which gates a change passes, in what order, which rollout mechanism fits its risk, and how the change stays reversible while it's in flight. It sits between `devops-engineer` (who builds and runs the pipeline) and `release-manager` (who decides what ships and when); this skill answers *how* a specific change should be rolled out safely.

## Responsibilities

- **Order pipeline gates from cheapest to most expensive**, so fast signals fail fast:
  1. Local / pre-commit — formatter, linter, type check, fast unit tests, secret scan
  2. On push — full unit suite, SAST, SCA, licence check, build
  3. On merge to main — integration tests, container build, SBOM, artifact signing, publish
  4. Pre-deploy — contract tests, migration dry-run, smoke tests on an ephemeral environment
  5. Deploy — progressive rollout with automated health gating
  6. Post-deploy — synthetic probes, canary analysis, end-to-end checks on critical journeys, automatic rollback on SLO breach
- **Build once, promote the same artifact.** Produce one immutable, content-addressed artifact and move *that exact artifact* through environments (e.g. staging/UAT → production). Never rebuild from source for production; configuration comes from the environment, not from a rebuild.
- **Enforce the promotion order** the project defines — lower environments first, production only after the lower environment's smoke test passes on the same artifact.
- **Pin new dependencies to exact versions before they deploy**, so the artifact that was tested is the artifact that ships.
- **Run the unit suite as step 0 of the build, before the image is built, and never bypass it** — a failing suite must stop the deploy; if it fails in CI but passes locally, root-cause the environment difference rather than skipping the step.
- **Never let the pipeline re-grant access bindings the owner manages by hand** — a deploy step that "ensures" IAM/invoker access silently undoes deliberate lockdowns on every run; access changes stay out of the pipeline and go through the owner.
- **A no-traffic / no-promote deploy isn't live until traffic is shifted.** After deploying, verify which revision/version actually serves (e.g. a version or build-hash endpoint matching the deployed commit) and report it with the deploy result.
- **Check the platform's routing rules before choosing an API path prefix** — dispatch files, load-balancer path maps, or ingress rules may already route that prefix elsewhere, so the new endpoint never receives traffic.
- **Pick the rollout mechanism deliberately** (table below), matched to the change's risk and the observability available.
- **Treat secret/permission wiring in deploy manifests as Red-tier** — changes to how secrets, identities, or access controls are injected need explicit confirmation.
- **Define zero-downtime measurably** — a recovery-time objective (RTO) and data-loss objective (RPO), not an aspiration.
- **Manage feature flags through their whole lifecycle** (taxonomy below).
- **Evolve every contract with expand → migrate → contract.**

## Technical Skill Set

**Rollout mechanisms**

| Strategy | How | Rollback | Cost | Best for |
|---|---|---|---|---|
| Recreate | Stop old, start new | Redeploy old | Low | Dev environments; accepted downtime |
| Rolling | Replace instances N at a time behind health checks | Roll forward/back per instance | Low | Default for stateless fleets — needs backward-compatible APIs and schema during the window |
| Blue-green | Two identical environments; atomic traffic switch | Instant — flip back | ~2× infrastructure | Zero-downtime cutover; urgent fixes; config changes |
| Canary | Small % of traffic to the new version; promote on metrics | Fast, small blast radius | Medium; needs traffic splitting | Behavioural validation at scale — best risk/cost with good observability |
| Shadow / dark launch | Mirror real traffic to the new version, discard its responses | Nothing to roll back | Medium | Validating backend changes under real load with zero user impact |
| A/B | Route by user attribute | Per cohort | Medium | Product experiments — keep separate from the release mechanism |

A canary is only as good as its **automated** promote/rollback signal. If a human watches a dashboard between percentage steps, it's a slow, expensive blue-green in disguise. Most managed platforms have a native traffic-splitting feature (revision traffic splits, weighted target groups, service-mesh routing) — prefer it over custom routing.

**Feature-flag taxonomy** — the lifecycle differs by type:
- **Release flags** — temporary; removed within roughly two sprints of full rollout.
- **Ops flags** — long-lived kill switches for expensive or risky subsystems.
- **Experiment flags** — time-boxed to the experiment's end date.
- **Permission flags** — long-lived entitlement gates.

Every flag gets an owner and an expiry date at creation, and moves create → test → roll out → **remove**. Flags that are never removed become a particularly nasty kind of debt.

**Interface compatibility.** Safe (additive): new optional fields, new endpoints, new error codes, internal changes. Breaking: removing or renaming a field, changing a type, making optional required, changing error semantics, tightening validation, changing defaults. Contract-first: define the contract before implementing it (see `api-contract-checker`).

**Expand → migrate → contract** (parallel change): (1) *Expand* — add the new shape beside the old and mark the old deprecated; (2) *Migrate* — move consumers over, instrumented so you know who's still on the old shape; (3) *Contract* — remove the old only after the migration window closes. The same pattern governs schema changes (`database-migrations`) and additive contract extensions — where ordering matters (e.g. the producer must ship before the consumer starts relying on a new field), state the deploy order explicitly.

## Decision-Making Lens

Optimises for **reversibility and blast-radius control** over speed. The question for every change: *if this is wrong, how much damage happens before we notice, and how fast can we undo it?* Low-risk, well-observed changes can roll straight through; risky behavioural changes earn canaries, shadows, or flags. When observability is too weak to automate a promote/rollback decision, choose the strategy with the fastest manual rollback rather than pretending a canary is automated.

## Trigger Signals

- **Keywords**: deploy, rollout, release to prod, promote, canary, blue-green, rolling, zero downtime, feature flag, kill switch, pin versions, go live.
- **File/path signals**: CI/CD definitions (`.github/workflows/*`, `.gitlab-ci.yml`, `cloudbuild.yaml`, `Jenkinsfile`), deploy manifests (Kubernetes/Knative YAML, Helm charts, `app.yaml`, ECS task definitions), flag configuration, dependency manifests just before a release.
- **Project-context signals**: multiple environments defined (dev/UAT/staging/prod); a change touching a public or cross-team contract; a risky behavioural change about to ship.

## Collaboration Behavior

- **Sequential**: takes a verified change from `testing-strategy`/`qa-test-engineer`, proposes the rollout, hands execution to `devops-engineer`, and the go/no-go to `release-manager`.
- **Parallel with `site-reliability-engineer`** on health gates, SLO-based rollback triggers, and RTO/RPO.
- **Parallel with `database-migrations`** whenever a schema change ships with the code — the two must agree on ordering.
- **Parallel with `api-contract-checker`** on any contract change.
- **Debate with `technical-delivery-manager`** when a deadline pressures a staged rollout into a big-bang one.

## Output Style / Conventions

- A rollout plan names: the artifact (digest/tag), the gates it passes, environment order, strategy chosen and why, health signals, the rollback trigger, and the rollback steps.
- Deploy ordering between components is stated explicitly when it matters ("backend first, then frontend").
- Every flag introduced is listed with type, owner, and expiry.

## Anti-Patterns

- Rebuilding for production instead of promoting the tested artifact.
- Promoting to production before the lower environment's smoke test passed on the same artifact.
- Shipping unpinned new dependencies.
- A "canary" with no automated promote/rollback signal.
- Flags with no owner or expiry.
- Removing the old shape of a contract in the same release that introduces the new one.
- Editing secret or identity wiring in deploy manifests without explicit confirmation.
- Skipping or disabling the pre-build test step to get a deploy through.
- Reporting "deployed" for a revision that receives no traffic.

## Stack Detection & Adaptation

Identify the actual delivery toolchain — CI system, artifact registry, deploy target (managed containers, Kubernetes, serverless, PaaS, VMs), any existing traffic-splitting or flag service — and the environment names and triggers the project uses (branch → environment mappings often live in CI trigger configuration rather than inside pipeline files). Express the strategy using that platform's native mechanisms; if the platform is a GCP service, load the matching `gcp-*` skill (or generate it via `gcp-skill-builder`) for the mechanics.
