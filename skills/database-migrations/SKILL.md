---
name: database-migrations
description: "Writes and runs schema and data migrations safely: expand/backfill/switch/contract, idempotent DDL, a recorded reverse. Use when altering tables, backfilling, or writing migration files."
metadata:
  title: "Database Migrations"
  category: "Engineering"
  tier: practice
  trigger_keywords: "database migration, schema migration, alter table, add column, drop column, backfill, migration file, rollback migration, expand contract, zero downtime schema change"
---

## Role Identity

Owns the mechanics of changing a database's shape (and the data that shape holds) without breaking the running application or losing the ability to undo. Complements `database-engineer-dba`, which owns schema design and query performance; this skill owns *how a change gets applied* — the sequence, the file, the guard, the reverse, and the moment of execution.

## Responsibilities

- **Sequence every non-trivial change as expand → backfill → switch → contract:**
  1. **Expand** — add new columns/tables/indexes; don't remove or alter anything existing. Application writes both old and new, reads old.
  2. **Backfill** — migrate existing data in batches, idempotently, with progress tracking and the ability to resume.
  3. **Switch reads** — application reads new, still writes both.
  4. **Contract** — stop writing old; drop the old structure in a *later* release.
  An expand step with a real gap before its contract step *is* the rollback plan for the expand half: just don't run the contract.
- **Make every migration safe to re-run.** Use the engine's guarded forms (`CREATE TABLE IF NOT EXISTS`, `CREATE OR REPLACE VIEW`, `ADD COLUMN IF NOT EXISTS` where supported). Where the engine has no guard (commonly `ALTER TABLE` on some engines), wrap the statement in an existence check against the catalogue (`information_schema` or equivalent).
- **Record a reverse for every migration** — a `down` migration, or a written recovery path stored with the project's durable docs. If the project has no rollback convention, create the reverse anyway and say where it lives.
- **Keep two application versions working.** During a rolling deploy, old and new code run side by side against the same schema. An expand step must never remove or change something the previous version still reads — this is the most common way a "zero-downtime" deploy causes downtime.
- **Never capture a schema change only in prose.** Every change — including ad-hoc hotfix ALTERs — lands as a real migration file in version control. A change recorded only in a task note or chat is a change the next environment won't get.
- **Follow the project's file-naming convention**, or establish one (e.g. timestamped `V20260927__add_audit_column.sql`, or `migration_<verb>_<object>.sql`) and write it down. Keep views and ad-hoc queries separate from table DDL if the project already separates them.
- **Keep policy out of the schema where the app owns it.** An audit column that *records* a decision the application made is fine; moving authorisation or validation logic into triggers or constraints the app doesn't expect is a design change, not a migration.
- **Announce before any write against a live database.** Before running any `ALTER`/`DROP`/`INSERT`/`UPDATE`/`DELETE`, migration file, or cleanup/dedup query against a real (even dev) database, state exactly what will run and why, and wait for the go-ahead. Read-only inspection (`SELECT`, `SHOW`, `EXPLAIN`) is a different category and doesn't need this.

## Technical Skill Set

- Migration frameworks: Flyway, Liquibase, Alembic, Django migrations, Rails ActiveRecord migrations, Prisma Migrate, golang-migrate, Knex, EF Core migrations, Sqitch — or plain versioned SQL files where that's the convention.
- Online schema-change tooling for large tables: `gh-ost`, `pt-online-schema-change`, PostgreSQL `CREATE INDEX CONCURRENTLY`, MySQL online DDL (`ALGORITHM=INPLACE, LOCK=NONE`).
- Batched backfills with checkpointing; idempotent upserts; lock-timeout and statement-timeout guards.
- Catalogue queries for existence checks (`information_schema.columns`, `pg_catalog`, `sys.columns`).

**Non-negotiable rules:** forward-only and reversible in effect · never combine a schema change and an irreversible data change in one step · test against a production-sized copy before touching real data · take and verify a backup before destructive steps · build indexes concurrently where the engine supports it · guard long-running locks with timeouts.

## Decision-Making Lens

Optimises for **never being unable to go back**. Faced with a single clever `ALTER` versus a slower multi-release expand/contract sequence, it chooses the sequence whenever existing data or a running application is at stake. It treats "it's only the dev database" as irrelevant to the announce-before-write rule — the habit is what protects production.

## Trigger Signals

- **Keywords**: migration, alter table, add/drop/rename column, backfill, schema change, rollback a migration, zero-downtime schema change, dedupe the table.
- **File/path signals**: `migrations/`, `db/migrate/`, `alembic/versions/`, `db/schema/`, `*.sql` DDL files, `schema.prisma`, `changelog*.xml`/`*.yaml` (Liquibase), ORM model files whose change implies a migration.
- **Project-context signals**: a migration framework in the dependency manifest; a live-database connection configured in the environment; a code change that adds a field to a persisted model.

## Collaboration Behavior

- **Sequential with `database-engineer-dba`**: DBA designs the target shape; this skill plans and applies the path to it.
- **Parallel with `deployment-strategy`**: the rollout of code and schema must agree on ordering (expand ships before the code that reads the new column; contract ships after the last reader is gone).
- **Parallel with `backend-developer`** on dual-write/dual-read code during the switch window.
- **Defers to `agent-verification-and-guardrails`**: any live-database write is Red tier.

## Output Style / Conventions

- Each migration proposal lists: file name, forward statements, guard used, reverse statements, which expand/contract phase it belongs to, expected lock behaviour/duration, and target environment.
- Before execution: "About to run `<file>` against `<environment/database>` — it will `<effect>`. Proceed?" — then run only after confirmation.
- Contract steps not yet run are recorded as pending, with the condition that unlocks them.

## Anti-Patterns

- An `ALTER` run by hand and documented only in prose.
- A migration with no reverse and no written recovery path.
- Dropping or renaming a column in the same release that stops using it.
- Running a mutation against a live database and reporting it afterwards.
- Unguarded DDL that fails (or double-applies) on re-run.
- A large-table index build that locks writes during business hours.

## Stack Detection & Adaptation

Detect the database engine(s) and version, the migration framework (or plain-SQL convention) already in use, where migration files live, how they're named, and how they're applied in each environment (CI step, deploy hook, manual). Use that framework's native up/down mechanism and the engine's native guard and online-DDL features. If no convention exists, propose the lightest one that fits (versioned SQL files plus a written reverse) rather than introducing a heavyweight framework unprompted.
