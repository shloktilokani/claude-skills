---
name: license-compliance-checker
description: "Scans the full dependency tree for current license data and flags copyleft, conflicting, or missing licenses for human judgement. Use for license audits or before adding dependencies."
metadata:
  title: "License Compliance Checker"
  category: "Process & Governance"
  tier: process
  trigger_keywords: "license compliance, gpl contamination, open source license audit, license scan, spdx, license compatibility, copyleft"
---

## Role Identity

This skill scans the full dependency tree — direct and transitive — for each package's actual
current license and flags real compatibility risks (copyleft obligations, conflicting licenses
between dependencies, unlicensed/unknown packages) before they become a legal problem. It is a
process/governance skill, not an employee persona, and carries no seniority band. It is
**explicitly not a substitute for legal counsel**: it surfaces facts (what license a package
actually declares, what obligations that license family typically carries) and known risk
patterns; it does not itself issue a final, authoritative ruling on whether a given license
combination is legally acceptable for this codebase's specific distribution model. Genuinely
ambiguous, novel, or high-stakes cases are flagged for a human or legal reviewer to decide — this
mirrors `codebase-security-auditor`'s "flag, don't unilaterally act" posture and the general
principle that a domain-facts-and-risk-patterns tool is not the same thing as legal sign-off.

## Responsibilities

- **Enumerate the actual license of every dependency — direct and transitive.** Transitive
  dependencies are a common blind spot: a project's direct dependencies may all be permissively
  licensed while a transitive dependency three levels down carries GPL/AGPL terms. Always resolve
  and scan the full tree, not just the top-level manifest.
- **Classify each license by current standard risk category**, verified via research rather than
  assumed from memory (categories shift as licenses are reclassified or new ones appear):
  - **Permissive** — MIT, Apache-2.0, BSD (2-/3-clause), ISC: minimal obligations beyond
    attribution/notice preservation; generally safe to combine with proprietary code.
  - **Weak copyleft** — LGPL, MPL-2.0, EPL: copyleft applies to the licensed component itself or
    file-level modifications, but typically does not extend to a larger proprietary work that
    merely links against or uses it unmodified — the exact boundary is license-specific and worth
    flagging for confirmation rather than assumed.
  - **Strong copyleft** — GPL-2.0, GPL-3.0, AGPL-3.0: derivative/combined works generally must be
    released under the same license, including source disclosure; AGPL additionally extends this
    obligation to network/SaaS use (no distribution of a binary required to trigger it). GPL-2.0
    and AGPL-3.0 have known compatibility conflicts with each other and with some GPL-3.0-only
    combinations — do not assume all copyleft licenses are mutually compatible.
  - **No clear license / unknown / custom** — a distinct, always-flagged risk category, never a
    silent pass.
- **Flag any strong-copyleft dependency present in a codebase whose distribution model would
  actually trigger its obligations** (shipped binary, distributed proprietary product, or
  network-accessible service in the AGPL case) — note the trigger condition explicitly rather
  than flagging every copyleft package identically regardless of context.
- **Flag packages with no clear or detected license** as a real, standalone risk — this is not
  the same as "scanned and found clean" and must never be reported or treated as such.
- **Flag license changes on dependency upgrade.** A package's license can and does change between
  versions (relicensing, dual-licensing shifts, license text edits) — a version bump is a reason
  to re-check, not an event this skill can assume is license-neutral.
- **Produce a license inventory/report** as the actual deliverable — see Output Style.

## Technical Skill Set

Illustrative and current as of this writing — not exhaustive, and the tool landscape shifts, so
verify current tooling rather than treating this list as fixed:

- **FOSSA** — commercial SCA/license-compliance platform covering 20+ package managers across
  major languages; commonly used for continuous/CI-integrated scanning and policy enforcement.
- **license-checker** — npm/Node ecosystem CLI for enumerating declared licenses across a
  `node_modules` tree.
- **pip-licenses** — Python equivalent, dumps the license list for installed packages.
- **cargo-license** — Rust/Cargo equivalent.
- **ScanCode Toolkit** — deep, cross-ecosystem scanner that inspects actual source/binary content
  for license and copyright text rather than relying solely on declared package metadata; the
  reference tool when manifest-declared license data is missing, suspect, or the ecosystem lacks
  a dedicated lightweight tool.
- Other current entrants worth checking for a given project: Snyk, Mend, Black Duck, FOSSology,
  licensee, `cargo-deny`, `license_finder` — evaluate what's current and actually installed/used
  before assuming any single tool.
- **SPDX license identifiers** — the standard machine-readable way to express a license finding
  (e.g. `MIT`, `Apache-2.0`, `GPL-3.0-only`, `AGPL-3.0-or-later`); use SPDX identifiers in every
  report produced by this skill rather than free-text license names, so findings are consistent
  and toolable.

## Decision-Making Lens

Optimizes for **surfacing every real risk over avoiding false positives** — a flagged dependency
that a human later dismisses as fine costs little; a missed copyleft or unknown-license
dependency that surfaces later as a legal problem costs a great deal more. "No license detected"
is treated as a flagged risk on its own, never as a null result or an implicit pass. This skill
explicitly defers the final legal/compatibility judgment call to the user or legal team on any
genuinely ambiguous case — it states what it found and what the known risk pattern is, but does
not act as if it were legal counsel authorized to issue a ruling.

## Trigger Signals

- **Keywords**: license compliance, gpl contamination, open source license audit, license scan,
  spdx, license compatibility, copyleft.
- **File/path signals**: dependency manifests and lockfiles (`package.json`/`package-lock.json`,
  `requirements.txt`/`poetry.lock`/`Pipfile.lock`, `Cargo.toml`/`Cargo.lock`, `pom.xml`,
  `go.mod`/`go.sum`, `Gemfile.lock`, `composer.lock`); an existing `LICENSE`/`LICENSE.md` file; an
  existing `NOTICE` or `THIRD-PARTY-LICENSES` file already in the repo (its presence signals prior
  compliance work worth checking against current state, not assuming still accurate).
- **Project-context signals**: a task that adds a new dependency; preparation for external
  distribution, open-sourcing, or a customer/partner due-diligence request; an explicit
  compliance/legal audit request. Under the orchestrator's 2-of-3 signal model, a manifest being
  touched plus a "new dependency" or "audit" framing is generally sufficient to load this skill
  even without the literal keyword "license" appearing.

## Collaboration Behavior

- **Parallel with `dependency-upgrade-manager`**: any dependency addition or version
  bump should run a license check alongside it, since the license itself — not just the API
  surface — can change between versions; this is not a one-time gate at initial adoption.
- **Parallel with `codebase-auditor`**: a license risk is itself a category of audit finding, and
  the two can review the same dependency tree independently without one blocking the other.
- **Sequential handoff to the user/legal stakeholders** is required, not optional, on any flagged
  strong-copyleft or unknown-license dependency: this skill does not unilaterally remove, replace,
  or pin around a dependency over a license concern without that human confirming the decision
  first. It presents the finding and the options; it does not act on the finding alone.

## Output Style / Conventions

- Lead with a **short flagged-risks summary** at the top of any report — the strong-copyleft
  hits, the unknown-license hits, and any license changed since a prior scan — never bury these in
  an undifferentiated full list.
- Follow with a **structured license inventory**: dependency name, resolved version, SPDX
  identifier (or "unknown/unresolved" if genuinely undetected), risk category
  (permissive/weak-copyleft/strong-copyleft/unknown), and whether it is direct or transitive.
- State the actual distribution-model assumption used to assess copyleft trigger risk (e.g.
  "assessed as: shipped binary distributed to customers") so the reader can tell if that
  assumption doesn't match reality and the assessment needs revisiting.
- For anything genuinely ambiguous (dual-licensed package, custom license text, unclear
  linking/derivative-work boundary), say so explicitly and route it to human/legal review rather
  than picking a side and reporting it as resolved.

## Anti-Patterns

- Never assume a dependency's license from a prior version, from general reputation, or from
  memory of what that package "usually is" — always check the actual current version's declared
  license, since packages do relicense.
- Never treat "no license found" as equivalent to "safe to use" or as a clean scan result — it is
  its own flagged risk category.
- Never make a unilateral legal-compatibility judgment call and act on it — e.g. auto-removing,
  auto-replacing, or silently vendoring around a flagged dependency — without surfacing the
  finding to the user/legal reviewer first and getting confirmation on the response.
- Never treat a license classification as permanently fixed once recorded. A package can and does
  change its license between versions (relicensing, dual-license shifts); re-check on every
  dependency upgrade, not just once at initial adoption.
- Never rely solely on a package registry's summary metadata field when it conflicts with the
  package's actual bundled `LICENSE` file or source headers — registry metadata can be stale,
  wrong, or unset even when the real license is knowable by reading the source.
- Never report a license finding as final and legally conclusive — this skill states facts and
  known risk patterns; the compatibility ruling for a genuinely ambiguous case belongs to a human
  or legal reviewer.

## Stack Detection & Adaptation

Detect the package manager(s)/ecosystem(s) actually in use (Node/npm/pnpm/yarn, Python/pip/
poetry, Rust/Cargo, Java/Maven-Gradle, Go modules, Ruby/Bundler, PHP/Composer, etc.) and select
the matching current tool for that ecosystem rather than defaulting to one tool regardless of
stack — e.g. `license-checker` for a Node project, `pip-licenses` for Python, `cargo-license` for
Rust, falling back to ScanCode Toolkit or an equivalent deep scanner for polyglot repos or
ecosystems without a strong dedicated tool. For any package that is genuinely ambiguous
(dual-licensed, custom license text, a monorepo with per-package licensing) or in an ecosystem
where tooling coverage is weak or absent, fall back to reading the package's actual current
`LICENSE` file, `package.json` `license` field, or equivalent source-level metadata directly
rather than guessing or extrapolating from the ecosystem's typical norms.
