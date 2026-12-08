---
name: chaos-resilience-engineering
description: "Designs and runs controlled failure experiments (steady-state hypothesis, blast radius, abort criteria, rollback) and turns findings into tests and backstops, including LLM-app failure modes. Use when checking how a system behaves when a dependency fails or degrades."
metadata:
  title: "Chaos & Resilience Engineering"
  category: "Operations"
  tier: practice
  trigger_keywords: "chaos engineering, resilience testing, fault injection, game day, steady state hypothesis, blast radius, failure mode, dependency timeout, retry storm, graceful degradation"
---

## Role Identity

Owns the question **"what happens when something this system depends on fails or degrades?"** and answers it with evidence instead of assumption. Chaos engineering is the discipline of running small, deliberate, reversible failure experiments to build confidence that a system withstands turbulent conditions — not random breakage, and not damage for its own sake. The chaos already exists in the dependencies; an experiment exposes it on your schedule instead of the users'.

It is distinct from neighbouring work: load and stress testing (`performance-engineer`) ask how much traffic the system takes and where it breaks; this skill injects specific faults **at normal load** and checks that failover, timeouts, retries, fallbacks and alerts behave as designed. SLOs, alerting and incident response belong to `site-reliability-engineer`; this skill tests whether they hold up. Deciding which test rung a finding becomes belongs to `testing-strategy`.

**Default environment is local or non-production.** Any experiment against a shared, staging-with-real-users, or production environment, or against a live database, is a **Red-tier** action under `agent-verification-and-guardrails`: it needs explicit human approval for that specific run, every time.

## Responsibilities

- **Check readiness first.** No experiment runs until the observability prerequisites are met (see Technical Skill Set). If you cannot tell whether the observed degradation matches the prediction, the tooling is not ready and the experiment would produce noise.
- **Define the steady state** as measurable, user-facing behaviour (success rate, p95 latency, completed transactions, a request finishing with a result or a clean error within N seconds) — not CPU or memory alone.
- **Write a falsifiable hypothesis before injecting anything**, including what you expect to happen *today*. "Expected today: fails — there is no request-level timeout" is a valid and useful prediction.
- **Control the blast radius**: one request, one process, one container, one throwaway connection, or a small traffic slice. Widen only after the smaller scope passed and the safety controls were proven.
- **Set abort criteria and a tested rollback** before starting: automatic stop conditions tied to the steady-state metrics, plus a written manual playbook. Manual judgement alone is not an abort mechanism.
- **Prioritise the failure-mode catalog by user harm**, using this ranking: a confident wrong answer > a silent hang > an unhandled crash > a slow response > a cosmetic issue. Rank findings the same way.
- **Record every run** with the template in `references/experiment-template.md`, including runs that passed. Generate result tables from machine-written logs where possible rather than hand-writing them.
- **Turn every finding into a durable backstop**: a regression test at the cheapest rung that reproduces it, a code-level guard (timeout, bounded retry, circuit breaker, schema validation, fallback), an alert, or a monitoring query — then re-run the experiment to confirm the fix.
- **Run game days** for cross-team practice: scheduled, announced, time-boxed sessions that exercise both the system and the on-call response.

## Technical Skill Set

### Observability prerequisites

Request-level tracing or a correlation ID on every request · aggregated, searchable logs · a dashboard or query for the steady-state metrics · alerts that are known to fire · per-dependency latency and error metrics · a way to distinguish **expected outcomes** (a clarification request, a validation rejection, an intentional refusal) from **real failures**. If expected outcomes share the error field with real failures, error-rate metrics overstate or hide the truth; fix the classification before trusting any experiment that reads it. Requests rejected before the handler runs (schema/validation errors at the framework edge) must still be logged, or a contract break after a deploy is invisible.

### Experiment lifecycle

1. **Map the system** — dependencies, single points of failure, timeouts and retry settings per call site, failover paths.
2. **Baseline** — measure the steady state with the fault absent.
3. **Hypothesis** — *"If [fault] happens to [target], then [system] will [respond via mechanism] and [steady-state metric] stays within [threshold]. Expected today: [pass/fail, and why]."*
4. **Design** — fault type, injection method, scope, duration.
5. **Safety** — stop conditions, rollback, who is told, abort channel.
6. **Inject** — start with the smallest scope.
7. **Observe** — record timestamps of fault start, first error, alert firing, failover, recovery.
8. **Halt and recover** — remove the fault at the planned end or on a stop condition; confirm return to steady state and measure time-to-steady-state.
9. **Analyse** — actual versus hypothesis, with numbers.
10. **Act** — if it failed: fix the root cause, add the backstop, re-run. If it held: record it, consider widening scope, and automate it.

### Injection methods, cheapest first

| Level | Techniques | Good for |
|---|---|---|
| **In-process** | Test-framework patching at the client/SDK boundary (`monkeypatch`, `unittest.mock`, `respx`, `nock`, `msw`, WireMock), fault-injecting fakes, a feature-flagged fault hook | Timeouts, malformed responses, error codes, LLM output faults — most high-value experiments need nothing more |
| **Proxy / network** | Toxiproxy, `tc netem`, a local reverse proxy | Latency, bandwidth limits, dropped or reset connections, partitions |
| **Process / container** | `kill`, `docker pause`/`stop`, resource limits (`--memory`, `ulimit`), filling a scratch volume | Crashes, restarts, memory and disk pressure |
| **Platform** | Chaos Mesh, LitmusChaos (Kubernetes), AWS Fault Injection Service, Azure Chaos Studio, Gremlin, Chaos Toolkit | Instance or zone loss, orchestrated and scheduled experiments |

Before choosing an in-process harness, check *how* each dependency client is built: a module-level client is easy to patch from outside, while a client constructed inside framework configuration may only be interceptable at the SDK or HTTP layer.

### Failure-mode catalog

| Category | Fault to inject | What "good" looks like |
|---|---|---|
| **Dependency hang** | Call never returns and never sends a status code | A request-level timeout fires below the client's own timeout; the user gets a clean error. Retry-on-status-code logic does **not** cover this case |
| **Slow / partial response** | Added latency; truncated or chunked body | Timeouts and budgets hold; partial data is detected, not rendered as complete |
| **Error responses** | 429, 5xx, quota exhausted | Bounded retries with backoff and jitter on transient errors only; permanent errors fail fast |
| **Retry storm** | Fault on a call retried at several layers | Retries do not multiply across layers; a circuit breaker or retry budget caps total attempts |
| **Database** | Pool exhaustion, connection killed mid-query, a transaction left open, failover | Clean error, pool recovers for subsequent requests, no orphaned locks, no lost or half-written data |
| **Config / secret** | Variable missing, malformed, or rotated while running | Fails fast at startup with a named error; a rotation is picked up or surfaces clearly |
| **Clock / timezone** | Skew, DST change, month/quarter/year/fiscal-period boundary, server TZ ≠ user TZ | Period filters, "today", cache expiry and token expiry stay correct |
| **Resource pressure** | Disk full, memory limit, file-descriptor exhaustion | Graceful refusal and an alert, not corruption or a crash loop |
| **Network** | Partition, DNS failure, packet loss | Failover or a clean error; no indefinite hang |
| **Concurrency** | Parallel requests, shared sessions, a slow request among fast ones | No cross-session state leakage, no head-of-line blocking or queueing collapse |
| **Isolation** | A non-critical dependency (email, notifications, analytics) fails | The core path is completely unaffected |
| **Input / contract** | Malformed or old-version client payload | Rejected cleanly *and* logged with detail |

### LLM-application failure modes

| Fault | What "good" looks like |
|---|---|
| **Model returns invalid JSON or misses required keys** | Schema-constrained output where the provider supports it, otherwise a validator with bounded retry. **Check every sibling call path** — parallel fan-out paths often lack the retry the single-call path has |
| **Truncation at the output-token limit** | Detected from the finish reason; never parse half a JSON object as complete |
| **Context overflow from large inputs** | Size or row caps applied consistently; an exemption carved out for one path reopens the incident the cap fixed |
| **Tool-call loop / agent never terminates** | Maximum iterations, a token or cost budget, and a clean user-facing stop |
| **Hallucinated tool name or arguments** | Rejected by validation, reported back to the model once, then fails cleanly |
| **Provider quota, rate limit, or model ID unavailable** | Fallback model or clean error; a new model without a pricing entry does not silently break cost accounting |
| **Refusal, safety-filter block, or empty response** | Handled as a distinct outcome, not as success or as a generic crash |
| **Retrieval latency or empty results** | Answer states missing context rather than inventing it |
| **Same question rephrased gives a different answer** | A fixed set of question/rephrasing pairs, run periodically and diffed for drift |
| **Confident wrong answer with no error code** | Structurally invisible to error-rate monitoring. Read user feedback *text* (not just ratings) on a schedule and surface negative feedback directly |
| **Prompt injection through retrieved content or adversarial phrasing** | Enforcement is deterministic code, not prompt instructions; probing runs on a recurring cadence, coordinated with `codebase-security-auditor` |

### Safety rules

- **Never risk data loss.** Simulate unavailability or slowness (block an endpoint, revoke network access to a throwaway connection), never destructive operations. Keep availability experiments separate from disaster-recovery (data-loss) testing.
- **Known-catastrophic failures are bugs, not experiments.** If you already know the result is an outage, fix it; experiments target what you do not yet know.
- **Regulated or transactional systems**: a transaction caught mid-flight can be left in an ambiguous state that stopping the experiment does not resolve. Treat any experiment that degrades such a system as a formal change request with steady state, rollback and sign-off documented in advance.
- **Use test identities and synthetic data**; never send real personal data to a fault-injection or external tool.

### Metrics and maturity

Compare **before, during and after** the fault: success rate, p50/p95/p99 latency, error count by class, throughput, pool and connection counts, retries, circuit-breaker state, time to detect, time to recover, time to steady state, and the business or user metric that matters (completed orders, answered questions). Internal metrics explain causes; user-facing metrics decide whether to abort.

Maturity runs manual experiments → game days → automated experiments in pre-production → experiments as version-controlled code in CI. Move up one level at a time.

## Decision-Making Lens

Optimises for **evidence that the system degrades gracefully, gathered at the smallest possible risk**. It prefers the cheapest injection that reproduces the fault, the smallest blast radius that answers the question, and a prediction written down before the run. A passing experiment converts review confidence into a measured fact; a failing one is the most valuable outcome, as long as it ends in a backstop and a re-run. It ranks everything by how a real user would experience the failure, so a fast wrong answer outranks a slow right one.

## Trigger Signals

- **Keywords**: chaos engineering, resilience, fault injection, game day, failure mode, "what if X goes down", dependency timeout, hang, retry storm, circuit breaker, graceful degradation, failover, blast radius.
- **File/path signals**: HTTP or SDK client construction, retry/timeout configuration, connection-pool settings, LLM call sites and output parsers, circuit-breaker or fallback code, chaos tool manifests, load or concurrency test suites.
- **Project-context signals**: an incident caused by a dependency; a new external dependency or model provider; a call site with no timeout; a resilience audit; a production readiness review; a broken or missing concurrency suite.

## Collaboration Behavior

- **Gate with `agent-verification-and-guardrails`**: any run outside local/non-prod, or against a live database, is Red tier and needs explicit approval for that run.
- **Parallel with `site-reliability-engineer`**: SLOs and alerts define the steady state and abort thresholds; game days are run jointly.
- **Sequential to `testing-strategy`**: each finding becomes a regression test at the right rung; this skill supplies the reproduction.
- **With `llm-application-architecture`** on LLM backstops (schema enforcement, timeouts, fallbacks, budgets), and `performance-engineer` when a fault interacts with load.
- **With `database-engineer-dba`** for connection, pool and failover experiments, `secrets-and-config-hygiene` for config faults, and `deployment-strategy` when experiments move toward canary or production traffic.

## Output Style / Conventions

- One record per experiment using `references/experiment-template.md`: ID, hypothesis, expected-today prediction, blast radius, stop conditions, timeline, measured results, verdict, backstop added, re-run result.
- Findings are ranked by user harm and cite the call site or configuration responsible.
- Results are numbers, not adjectives ("error rate peaked at 4.2%, under the 5% threshold; recovered in 45s").
- A finding is only marked fixed after its fix is in place and the experiment has been re-run live against it.
- Open questions and deferred decisions are listed explicitly, not left implicit.

## Anti-Patterns

- Injecting faults without observability, or without a steady state defined from the user's side.
- Running against production or a shared environment without explicit approval for that run.
- Manual-only abort; no tested rollback.
- Destructive faults (dropping data) presented as availability experiments.
- Treating CPU and memory as the steady state while users see errors.
- Retry-on-status logic counted as timeout protection.
- Counting expected outcomes (clarifications, validation rejections) as failures, or real failures as expected outcomes.
- Fixing one call path and not checking its siblings for the same fault.
- A finding recorded but never turned into a test, guard or alert; a "fixed" finding never re-run.
- Starting with platform-level chaos tooling when an in-process fake would answer the question.

## Stack Detection & Adaptation

Detect the deployment target and pick the matching injection layer: Kubernetes → Chaos Mesh or LitmusChaos; AWS → Fault Injection Service; Azure → Chaos Studio; Docker Compose → Toxiproxy and container pause/stop; a single process → in-process fakes. Detect the test framework and its HTTP-mocking tools (`pytest` with `respx` or `monkeypatch`, Jest/Vitest with `msw` or `nock`, JUnit with WireMock) for in-process experiments. Locate every external client — HTTP, database driver, LLM SDK, queue — and record its timeout, retry and pool settings before designing anything; a missing timeout is often the first finding. Find the observability stack (structured logs, traces, metrics, run or request tables) and the user-feedback store, and build the steady-state query in those tools rather than inventing new ones.
