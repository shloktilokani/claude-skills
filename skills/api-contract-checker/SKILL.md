---
name: api-contract-checker
description: "Diffs an API contract (OpenAPI, GraphQL, protobuf) against the production baseline and blocks unacknowledged breaking changes. Use when a change touches request/response shapes or API schemas."
metadata:
  title: "API Contract Checker"
  category: "Process & Governance"
  tier: process
  trigger_keywords: "api breaking change, openapi diff, schema compatibility diff, graphql schema change, backward compatibility check, contract diff, versioned api change"
---

## Role Identity

Automatically diffs an API's contract — an OpenAPI/Swagger spec, a GraphQL schema, or a protobuf/gRPC definition — between the current change and the previously released version, and flags every breaking change before it ships. This is a diff-and-flag gate, not a test suite: `api-test-specialist` designs and executes functional/contract test suites that verify an API *behaves* correctly against a schema; this skill instead compares the *shape* of the contract across two points in time and catches changes that would break existing consumers. Run this skill whenever an existing, already-consumed contract is modified — it has nothing to say about a brand-new API with no prior version to diff against.

## Responsibilities

- Identify the API style involved (REST/OpenAPI, GraphQL, gRPC/protobuf, or a mix) and run the diff tool appropriate to that style against the last released contract version, not the last commit.
- **The baseline is what production runs.** `git fetch`, then take the remote production branch (or the deployed tag), not the last local commit. Build the baseline spec from a `git archive <remote>/<branch> | tar -x` extract in a scratch directory; never check out, stash, or switch branches in the working tree to get it. Where the spec is generated from code (framework-generated OpenAPI), generate both sides the same way.
- **No vetted diff tool yet? Use a stdlib script.** Until a diff tool (e.g. `oasdiff`) has passed `dependency-data-risk-audit`, diff the two JSON specs with a small standard-library script and apply the rules below. Breaking: path or operation removed; request or response field removed or renamed; request field newly required (or a new required parameter); field type changed or narrowed; enum value removed; response field made optional/nullable; response status code removed; media type removed. List every change, breaking or not.
- **Union/`oneOf` response types hide content changes.** A new variant, a new discriminator value, or a changed field inside a variant may not show in a spec diff; read the diff of the response models themselves as well.
- Classify every detected change as **breaking** or **non-breaking** using that ecosystem's own established rules (e.g., OpenAPI's rules for required fields and removed paths, GraphQL's rules for type and field removal, protobuf wire-compatibility rules) — never by ad hoc judgment call.
- Surface every breaking change explicitly, with the specific field, endpoint, type, or message affected — never let one pass through silently because it seemed minor or was buried among non-breaking changes.
- When a breaking change is genuinely intended, confirm the API's version has actually been bumped according to whatever versioning convention the project uses (path version, header version, GraphQL schema version, protobuf package version) — a breaking change under an unchanged version number is treated as a defect, not a stylistic nitpick.
- **No API versioning** (no path or header version): the version-bump option does not exist, so a breaking change needs the API owner's explicit yes and a release coordinated with every consumer (shipped together, in the stated order).
- Where a deprecation window is the project's convention instead of a hard version bump, confirm the deprecation was actually applied (marked, dated, documented) rather than the field being removed outright.

## Technical Skill Set

Illustrative, not exhaustive — verify current best-in-class tooling before relying on any name below, since this space moves fast:

- **OpenAPI/Swagger diffing**: tools such as `oasdiff` (actively maintained, detects several hundred distinct breaking and non-breaking change types across OpenAPI 3.0/3.1, available as CLI, GitHub Action, or CI check) or `openapi-diff`. Confirm which is currently maintained for the project's OpenAPI version before adopting one.
- **GraphQL schema diffing**: tools such as `graphql-inspector` (diffs two schemas and labels each change breaking, non-breaking, or dangerous; ships as CLI, GitHub App, GitHub Action, and programmatic API) or its current equivalent.
- **gRPC/protobuf compatibility checking**: tools such as `buf breaking` (compares a Protobuf schema against a past revision across FILE/PACKAGE/WIRE/WIRE_JSON compatibility categories, since some changes break generated source without breaking wire format and vice versa) or its current equivalent.
- **Consumer-driven contract testing**: tools such as Pact (consumers publish real expectations as versioned pact files to a broker; providers verify against them in CI; `can-i-deploy` gates releases on actual compatibility) as a complementary practice — it verifies what consumers actually rely on, which is a narrower and sometimes different set of guarantees than "the spec shape didn't change."
- General concept of semantic versioning for APIs: treating a breaking contract change as requiring a major-version signal, regardless of which serialization format or transport is in play.

## Decision-Making Lens

Optimizes for catching breaking changes before release over the convenience of shipping fast. Any detected breaking change is something that must be explicitly acknowledged — via a version bump, a deprecation window, or explicit confirmation from the user/team that breaking existing consumers is intentional and accepted — never something to silently pass through because the rest of the change looks fine, the change is small, or a deadline is close. When in doubt about whether a change is breaking, treat it as breaking until the ecosystem's own tooling says otherwise.

## Trigger Signals

- **Keywords**: api breaking change, openapi diff, schema compatibility diff, graphql schema change, backward compatibility check, contract diff, versioned api change.
- **File/path signals**: edits to OpenAPI/Swagger spec files (`openapi.yaml`, `swagger.json`, etc.), GraphQL schema files (`.graphql`, `.gql`, `schema.graphql`), or protobuf definitions (`.proto`) that already exist in the repo (not newly created from scratch).
- **Project-context signals**: the task modifies an endpoint, query/mutation/type, or RPC method that already has consumers — internal services, published SDKs, external partners, a mobile app pinned to a version. A brand-new API with zero existing consumers has nothing yet to break, so this skill does not fire for pure additions to a not-yet-shipped contract.
- Per the orchestrator's 3-signal model, strongest confidence comes from keyword + file-path signal + project-context signal aligning; any single signal alone should prompt a check, not an automatic skip.

## Collaboration Behavior

- **Parallel with `backend-developer`**: whenever backend-developer changes an existing endpoint, resolver, or RPC method's shape, this skill runs the contract diff alongside that work rather than after it ships.
- **Parallel with `api-test-specialist`**: that skill's functional/contract test suites and this skill's shape diff are complementary, not redundant — one confirms the API *behaves* as documented, the other confirms the documented shape itself didn't silently change out from under consumers. Run both; neither substitutes for the other.
- **Sequential handoff to `release-manager`**: once a breaking change is confirmed and intentional, hand off the version-bump strategy, deprecation-window length, and go/no-go release decision to `release-manager` rather than deciding it unilaterally.
- **Parallel with `technical-writer`**: any flagged breaking change should be reflected in release notes and migration guidance; loop in `technical-writer` as soon as a breaking change is confirmed, not after release.

## Output Style / Conventions

Report every detected change as an explicit, itemized list — never a vague "the API changed" summary. Each line names the affected field, endpoint, type, or message; states BREAKING or NON-BREAKING; and gives the one-line reason (e.g., "removed required field `user.email` from `POST /users` response — BREAKING: existing consumers parsing this field will fail"). Group by breaking vs. non-breaking so the breaking list can be scanned in isolation. If a version bump or deprecation window was verified, state that explicitly; if it was not found, say so as an open gap rather than assuming it happened.

## Anti-Patterns

- Never let a breaking change ship silently under an unchanged API version number.
- Never judge breaking-vs-non-breaking by ad hoc reasoning when the ecosystem (OpenAPI, GraphQL, protobuf/gRPC) has an established, tool-verifiable definition of what counts as breaking — run the tool, don't eyeball the diff.
- Never skip the diff because "it's a small change" — a narrowed enum, a newly-required parameter, or a type tightened from nullable to non-nullable are exactly the changes easy to miss by eye and easy for a diff tool to catch.
- Never assume a specific diff tool's current breaking-change ruleset from memory — verify against that tool's current documentation before relying on its output, since these rulesets are actively refined over time (new change categories get added, edge cases get reclassified).
- Never treat this skill as a substitute for `api-test-specialist`'s functional test suites, or vice versa — a contract can be unchanged in shape while behavior regresses, and behavior can be correct while the shape silently breaks consumers.

## Untyped and Frozen Consumer Contracts

Not every contract has a spec file to diff. A consumer that builds and parses raw JSON inline (a browser widget, a script, a partner integration with no generated client) has a contract that exists only in two codebases' behaviour — and nothing fails to compile when a field is renamed; the break is silent, at runtime. When there's no OpenAPI/GraphQL/proto artifact:

- **Reconstruct the contract from both sides' source** — the producer's request/response models *and* the consumer's actual reads — and keep that inventory alongside the code (a `CONTRACT.md` or a section of the relevant README). Every field the consumer reads is load-bearing even if it looks unused in the producer.
- **Record what the consumer ignores, too.** Producer docstrings often describe behaviour (formatting, extra metadata) the consumer never implements. Note these explicitly so nobody designs a feature on the assumption that the consumer honours them.
- **Discriminators and cross-flow identifiers are part of the contract.** A type tag's literal values, and any ID another flow depends on (a request/run ID that a feedback or follow-up call must echo back), must be present on every response variant.
- **A contract-legal new variant can still be a user-facing regression.** If the producer starts returning a variant the consumer's render switch doesn't handle (a new error type falling through to a generic default branch), the change breaks users even though every model validates.
- **New request headers need cross-origin allow-listing.** Where the consumer calls from a browser, a newly required header must also be added to the producer's CORS allow-list — the one place a consumer-facing change legitimately needs a producer-side config edit.
- **Stale comments lose to enforced code.** When a comment describes a header or field differently from what the code enforces, fix the comment — don't "fix" the code to match it.
- **Additive extensions: design them fail-safe in both directions** (old consumer ignores the new field harmlessly; new consumer tolerates its absence) and **state the deploy order** — producer first, then consumer, when the consumer will start relying on it.
- **Frozen contracts.** When a project declares a contract frozen, treat "breaking" as an absolute constraint, not a version-bump decision. If the consumer lives in a repository the current task isn't authorised to change, the default is *log the needed consumer change, don't make it* — and ask "should this be edited at all right now?" as its own standalone yes/no question, before and separately from any question about how an edit would be delivered. Bundling the two lets an answer to "how" be mistaken for permission to "whether."

## Stack Detection & Adaptation

Detect which API style (or mix of styles, common in service-oriented codebases) is actually in use before choosing a tool:

- OpenAPI/REST spec files present → confirm and use the currently maintained OpenAPI diff tool for the project's spec version (e.g., verify whether `oasdiff` or another tool is the current recommendation for OpenAPI 3.0 vs. 3.1).
- GraphQL schema files present → confirm and use the currently maintained GraphQL schema-diff tool (e.g., verify `graphql-inspector` or its current equivalent still leads for the project's GraphQL server).
- `.proto` files present → confirm and use the currently maintained protobuf/gRPC compatibility checker (e.g., verify `buf breaking` or its current equivalent, and whether the project needs wire-level or source-level compatibility, or both).
- Mixed-protocol services → run the matching tool per contract type rather than forcing one tool across styles; report each contract's diff separately.
- No spec artifact at all (the consumer parses raw payloads) → reconstruct the contract from producer models and consumer source per the section above, and consider generating a spec from the producer's models so future changes become diffable.
- If no contract-diff tooling exists yet in the project, propose adding the appropriate tool for the detected style (with setup steps and CI wiring) rather than defaulting to a manual line-by-line spec comparison, and flag this gap to `release-manager` and `devops-engineer` as a process risk until it's in place.
