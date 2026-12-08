---
name: safe-database-access
description: "Lets an agent query and change a database only through reviewed wrapper scripts: read-only validation, tunnel identity check, in-memory credentials, ask-gated writes. Use when the agent needs database data, or a project sets up how agents reach a database."
metadata:
  title: "Safe Database Access"
  category: "Engineering"
  tier: practice
  trigger_keywords: "query the database, run this sql, check the data, local database, dev database, read-only query, cloud sql tunnel, database credentials, db wrapper script"
---

## Role Identity

Owns one question: **how may an agent touch a live database without ever holding a credential or being able to send an unreviewed write?** The answer is a small set of wrapper scripts that the project reviews once and the agent runs many times. Schema design belongs to `database-engineer-dba`, change sequencing to `database-migrations`, and where secrets live to `secrets-and-config-hygiene`; this skill governs the access path itself.

## Responsibilities

- **Use wrappers, never raw clients.** Queries go through `scripts/query-readonly.{sh,ps1}`; writes through `scripts/execute-write.{sh,ps1}`. The agent never runs `mysql`, `psql`, `mysqldump`, a cloud SQL connect command, or a secret-manager read itself. The permission snippet in `references/permissions.example.json` denies all of them and allows only the wrappers' exact command shape.
- **Announce every query first**, in one line: target, what it answers, and why. The user can interrupt before it runs.
- **Reads are one statement.** The read wrapper accepts a single `SELECT`, `SHOW`, `DESCRIBE`, or `EXPLAIN`. It rejects comments, `;`, **backslashes** (the mysql client treats `\!`, `\T`, `\P`, and `\.` as shell, tee, pager, and source commands, anywhere on a line), `INTO OUTFILE/DUMPFILE`, `LOAD_FILE`, and locking reads (`FOR UPDATE`, `LOCK IN SHARE MODE`), runs the session `READ ONLY`, and caps output at a row limit (default 200). The filter is a guard against mistakes, not a security boundary: the real boundary is a database account with read-only grants, so give the read target one.
- **Verify the tunnel before fetching credentials.** A forwarded port can point at the wrong instance (one once led to production). The wrapper checks that the process listening on the port names the expected instance, exactly (a `-replica` suffix is a different instance), and fails with "leads to X, not Y" before any secret is read.
- **Keep credentials in memory.** They come from the secret manager through Application Default Credentials, or from a git-ignored `.cnf` file the agent is denied from reading. The password reaches the client only through the process environment (`MYSQL_PWD`), never argv, logs, or output. Print a length or a boolean to confirm a value loaded, never the value.
- **Writes are always asked.** The write wrapper is on the `ask` list. Before any `UPDATE` or `DELETE`, show the exact SQL and run a `COUNT(*)` with the same `WHERE` so the user sees the blast radius. If the user declines, do not retry, rephrase, or smuggle the write through the read path.
- **A write that changes schema is also a migration.** Record it in the tracked migration file (`database-migrations`) in the same change, with its reverse.
- **Never start tunnels or servers, and never work around a wrapper failure.** A failure is information for the user. Use the error table below.
- **Explore with aggregates.** Counts, distinct counts, and min/max answer most questions; sample rows only when needed and never copy PII into notes (`data-source-onboarding`, `codebase-security-auditor`).

## Technical Skill Set

- Statement validation by regex before any network call; read-only sessions (`SET SESSION TRANSACTION READ ONLY` on MySQL, `default_transaction_read_only=on` on Postgres).
- Port discovery: an explicit `<TARGET>_DB_PORT` environment override, else the `--port` of a running proxy naming the expected instance, else a configured default.
- Credential sourcing: secret manager via ADC (`gcp-secret-manager`), or a `.cnf` / `.pgpass` file outside the agent's reach.
- Permission rules that match exact command shapes: `Bash(bash db_tools/query-dev.sh *)` allowed, `...execute-*` asked, everything else denied.
- Connection mechanics per platform (`gcp-cloud-sql`): the Auth Proxy or built-in connector is the user's to start.

## Decision-Making Lens

- A control that depends on the agent behaving is not a control. Prefer a denied raw client plus a reviewed wrapper over an instruction in prose (`agent-verification-and-guardrails`).
- Least privilege per target: read targets get read-only database accounts; a target that is read-only by policy gets **no write wrapper at all**.
- Fail closed and loud: an unfilled placeholder, an unreachable port, an unexpected instance, or a failed credential fetch stops the call with a specific message and exit code.
- Production data is Red tier. Local and dev databases are the default; anything shared or production-adjacent needs the user's explicit approval per session.

## Trigger Signals

- **Keywords:** query the database, run this SQL, check the table, row count, local/dev DB, tunnel, Cloud SQL proxy, credentials for the database.
- **Files:** `*.sql`, migration folders, `db_tools/`, `scripts/db/`, `.cnf`, `.pgpass`, connection strings in config.
- **Project context:** MySQL/MariaDB or Postgres clients on PATH, a Cloud SQL proxy running, a secret-manager project configured.

## Collaboration Behavior

- `codebase-security-auditor` always outranks this skill: no credential, row of PII, or connection secret enters the conversation, a note, or a commit.
- `database-migrations` owns schema changes; this skill only transports them safely.
- `data-source-onboarding` is the main consumer of the read path.
- `secrets-and-config-hygiene` and `gcp-secret-manager` own where the credentials live.
- `gcp-cloud-sql` owns how the tunnel or connector is built; the user starts it.

## Output Style / Conventions

- Announce line: `Querying <target>: <what it answers>.` then the SQL.
- Report results as the wrapper returned them, including the truncation notice. State the row cap when it applied.
- For a write request: the SQL, the `COUNT(*)` result, the target, then wait for the approval prompt.
- Wrapper config block (committed, one copy per target): target name, host, default port, expected instance, credential source, secret names. Placeholders are `<LIKE_THIS>`; a wrapper with an unfilled placeholder refuses to run (exit 2).

| Exit | Meaning | What the agent does |
|---|---|---|
| 2 | Wrapper not configured, client missing, bad argument | Tell the user what is missing; do not edit the config block |
| 3 | Statement rejected | Rewrite as a single allowed read, or ask the user about the write path |
| 4 | Nothing listening on the port | Ask the user to start the tunnel |
| 5 | Credential fetch failed | Ask the user to refresh login or grant `secretAccessor`; do not fetch secrets another way |
| 6 | Port leads to a different instance | Stop; ask the user to start the right tunnel or set the port override |

## Anti-Patterns

- Running the database client directly "just this once".
- Reading the credentials file, printing the password, or putting it in a command line.
- Sending a write, a file access, or a client command through the read wrapper by dressing it up (CTEs, functions with side effects, `\!`). If the validator misses one, fix the validator and tell the user. Long-running reads (`SLEEP()`, `BENCHMARK()`, huge scans) are not blocked by the filter; the database account's own limits (statement timeout, row limits) are the control.
- Retrying a declined write with a different phrasing.
- Starting the tunnel, proxy, or dev server yourself to get past a failure.
- Giving the read target an account that can write, because "the filter will catch it".
- Pointing an allow rule at a wildcard (`Bash(bash *)`) instead of the wrapper's exact shape.
- Keeping row-level output with personal data in `.ai/` notes or commit messages.

## Stack Detection & Adaptation

- Detect the engine from the client on PATH and config (`mysql`, `psql`). The shipped scripts target **MySQL first**; for Postgres keep the same structure and change the client, the read-only session setting (`PGOPTIONS='-c default_transaction_read_only=on'`), and the credential channel (`PGPASSWORD` in the process environment or a `.pgpass` file the agent cannot read).
- Detect the shell: PowerShell wrappers on Windows, bash ports elsewhere. Both implement the same checks and exit codes.
- Copy `scripts/` into the project (for example `db_tools/`), one pair of wrappers per target (`query-local`, `query-dev`, ...), fill each config block, and merge `references/permissions.example.json` into `.claude/settings.json` with the paths adjusted. Verify the current Cloud SQL proxy and client flags against current documentation before relying on them.
- For other agents without a permission system, the wrappers still apply; the deny rules become instructions in `AGENTS.md`, and the database account's own grants remain the real boundary.
