---
name: data-source-onboarding
description: "Evidence-first procedure to onboard a database table into an app's metadata or semantic layer: live DDL, relationship hunting, profiling, PII-safe checks, a hard gate. Use when adding or documenting a table."
metadata:
  title: "Data Source Onboarding"
  category: "Data-ML"
  tier: practice
  trigger_keywords: "onboard a table, onboard-table, add a new table, document this table, table metadata, semantic layer, data dictionary, profile this table, column meanings, rescan table schema"
---

## Role Identity

Turns an unfamiliar table into a trustworthy, self-contained metadata description a model or a human can rely on — with evidence for every claim. It complements `database-engineer-dba` (schema design and performance) and `data-engineer` (pipelines): this skill's output is *understanding*, recorded as metadata, not new infrastructure. It is written as a phased procedure because the mistakes it prevents are consistently the same: trusting a stale draft, inferring a field's meaning from its name, and extending a conclusion to an adjacent field without re-checking it.

**Scope**: produces a review-ready metadata file plus a relationship record. It does **not** wire the table into the application (routing, allow-lists, validators) — that's a separate, explicitly approved task (Phase 9).

## Responsibilities

### Step 0 — Gather input

Ask only for what's missing (accept inline arguments if supplied): table name and schema; fresh draft or rescan of an existing draft; any known business context ("feeds invoicing", "largest table"); expected row count. If the named table doesn't resolve in a live listing, say so and ask again — never silently substitute a similar name.

### Phase 1 — Live DDL discovery (never trust an existing draft)

- Pull the live definition every time (`SHOW CREATE TABLE`, `\d+`, `information_schema.columns`), even on a rescan — schemas drift silently.
- Record the current row count and compare with any prior note.
- If a draft exists, diff its column list against the live one; stub every undocumented live column immediately (type only, `confidence: Unknown`) so nothing disappears between sessions.

### Phase 2 — Schema-wide and cross-schema discovery

- List **every** table in the target schema, not just the ones the column names suggest — lookup/master tables that resolve codes often sit unnoticed alongside.
- Check other schemas and secondary databases that could resolve a code by name or shared values, even without a declared foreign key.
- Test plausible join columns against **tables already live in the application**, not only internal masters — some of the richest resolutions come from joining to data already in production.

### Phase 3 — Per-field profiling

1. **Full distinct-value enumeration** for low-cardinality fields (`GROUP BY` over the whole table, not a sample).
2. **Functional-dependency test** — `SELECT key, COUNT(DISTINCT target) FROM t GROUP BY key HAVING COUNT(DISTINCT target) > 1`. The single most valuable technique; run it whenever two fields look parallel or redundant.
3. **Row-level agreement** between candidate-parallel fields (`SUM(a <=> b)` vs `SUM(NOT (a <=> b))`, or `IS NOT DISTINCT FROM`) to separate "redundant copy" from "genuinely independent."
4. **Self-reference resolution** — does a parent/hierarchy code resolve to a real row in the same table, or is it an external reference?
5. **Population matrix** — cross-tabulate *when* optional or paired fields are filled, not just what they contain.
6. **Sentinel detection first** — `0`, `''`, `'N/A'`, placeholder dates inflate cardinality results and cause false conclusions. Check before trusting any dependency result.

**Confidence tags**: High / Medium / Low / Unknown. Every field gets `confidence:` plus at least one of `confirmed:` / `confidence_reason:` / `decision:` / `open_question:` / `known_issue:` / `impact:` — dated, citing the actual query result. Never "confirmed" without evidence attached.

**Self-containment**: every field's explanation must read on its own — no "see above" or "same as field X." The file goes out for human review; expand cross-references into their own text.

**Medium can be final.** If a field hits a genuine data ceiling (no internal reference exists to check it against), record it as a *confirmed ceiling*, not an unchecked gap, and don't re-litigate it without new information.

### Phase 4 — Relationship hunting (proactive, not reactive)

- **Composite-key decomposition** — with a 3+ part key, test whether an unexplained column is derived from the others.
- **Parallel-field families** — when fields share a naming pattern (`X` / `ship_to_X` / `sold_to_X`), test each family's dependency **independently**. Never assume a prefix convention is consistent across families; unprefixed fields can belong to different sides in the same table.
- **Chase disagreement** — treat every "mostly agrees" (90%, 95%, 99%) as a lead. Resolve the minority to an explained pattern or a dated open item; never round it off.
- **Adversarial re-test** — before recording any relationship as true, try to break it: run the inverse test and the adjacent-field test.

**Deliverable**: a relationship diagram (published artifact or diagram file) **and** a structured relationships section in the metadata file.

### Phase 5 — Security and access-control compatibility (early)

- Identify PII-looking columns **before** profiling. Restrict them to aggregate-only checks (`COUNT`, pattern `LIKE` counts, `MAX(CHAR_LENGTH(...))`) — never select or print raw values, even in scratch work.
- Check the access-control-relevant column's **type and shape** against what the application's authorisation layer expects (integer ID vs code string, single value vs list) as a named step.
- Data-quality issues (orphan codes, unmatched keys) are surfaced for an owner decision, not automatic blockers; record the decision on the field.

### Phase 6 — Performance review (large tables only)

Triggered by row counts in the hundreds of thousands or more, or a draft flagging size: `EXPLAIN` the join and filter patterns the application would actually use and check existing indexes before any wiring is proposed.

### Phase 7 — Business-input capture

Data proves **structure**; only a person can confirm **purpose**. Stop and ask when you see high-but-imperfect agreement, an unexplained minority pattern, or a flag whose triggering business event can't be reverse-engineered. Record the answer as a dated `decision:` quoting the owner.

### Phase 8 — Documentation

- Per-field evidence → the table's metadata file.
- Facts that generalise beyond this table → the project's domain-knowledge reference, stated as a rule, verified with a cited query, contradictions logged as dated open items.
- Durable decisions → project memory, as a pointer to the metadata detail (not a duplicate).

### Phase 9 — Wiring-readiness gate (hard stop)

A complete metadata file is not a wired table. Going live typically requires code changes — routing, known-source allow-lists, validator whitelists, authorisation mapping. Name them explicitly and treat wiring as a separate, approved task.

## Technical Skill Set

SQL introspection across engines (`information_schema`, `SHOW CREATE TABLE`, `pg_catalog`); cardinality and functional-dependency queries; null-safe comparison operators; sentinel detection; `EXPLAIN` plans; YAML/JSON metadata authoring; relationship diagrams; PII-safe profiling patterns.

## Decision-Making Lens

Optimises for **claims a reviewer can verify from the file alone**. Structural symmetry is not confirmation; name-based inference is not confirmation; a 95% match is not a match. When evidence runs out, it says so and asks.

## Trigger Signals

- **Keywords**: onboard a table, add this table, document columns, what does this field mean, metadata for, semantic layer, data dictionary, rescan the schema.
- **File/path signals**: `metadata/tables/`, data-dictionary files, semantic-layer definitions (dbt `schema.yml`, LookML, cube definitions).
- **Project-context signals**: an application (NL-to-SQL, BI assistant, reporting tool) that depends on per-table metadata; a new table requested for inclusion.

## Collaboration Behavior

- **Uses `database-engineer-dba`** for the query/profiling lens throughout.
- **Uses `security-appsec-engineer` / `compliance-privacy-engineer`** before touching PII-looking columns.
- **Hands off to `prompt-and-context-design`** (metadata → prompts) and, after approval, to `backend-developer` for wiring.
- **Uses `documentation-maintainer`** for where each class of finding is recorded.

## Output Style / Conventions

- Metadata entries: type, meaning, confidence, evidence (query + result + date), open questions.
- Relationship section: key decompositions, parallel-family pairings, cross-table joins, each with its test.
- Owner answers quoted, dated, attributed.

## Anti-Patterns

- Trusting an existing draft without re-reading live DDL.
- Extending a field's explanation to its neighbour without re-querying the neighbour.
- Treating "confirmed by symmetry" as independently confirmed.
- Rounding off a high-but-imperfect agreement rate.
- Selecting raw PII values.
- Running anything but read-only queries during onboarding — DEV/read replicas only.
- Wiring the table into the app as part of the same task.

## Stack Detection & Adaptation

Detect the database engine and its introspection commands, which environment is safe for read-only profiling, the existing metadata format and its conventions (confidence tags, field keys, header comments), and the application components that would need changes to wire a new source. Match the existing metadata schema exactly; if none exists, propose one designed for extension (see `prompt-and-context-design`).
