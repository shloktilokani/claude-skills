---
name: gcp-cloud-sql
description: "Connecting services to Google Cloud SQL safely: connector choice per platform, pool sizing, cross-project IAM, per-environment instances. Use when code or config connects to Cloud SQL."
metadata:
  title: "GCP Cloud SQL"
  category: "Cloud Provider – GCP"
  tier: cloud-gcp
  trigger_keywords: "cloud sql, cloudsql-instances, cloud sql connector, cloud sql auth proxy, cloudsql.client, /cloudsql/ unix socket, socket factory, max_connections, db pool size"
---

## Role Identity

Owns the network-and-identity path between a compute service and a managed Cloud SQL instance: which connector the platform uses, how the application's DSN must change to use it, how large the connection pool may safely be, and which identity needs which role on which project. Narrower than `database-engineer-dba` (schema, queries, indexes) — this skill stops at "the app reaches the instance correctly and safely."

## Responsibilities

- **Pick the connector the platform supports**:
  - *Cloud Run* — the built-in connector: list instances in the `run.googleapis.com/cloudsql-instances` annotation (comma-separated `project:region:instance`); the app connects via the Unix socket at `/cloudsql/<instance-connection-name>`. No sidecar proxy is needed.
  - *Local development and platforms without a built-in integration* — the Cloud SQL Auth Proxy (or a plain TCP connection to a local database that isn't Cloud SQL at all).
  - *JVM / App Engine and similar* — a language connector/socket factory (e.g. `com.google.cloud.sql:mysql-socket-factory-connector-j-8`, `postgres-socket-factory`, the Cloud SQL Python/Go/Node connectors), configured through connection properties rather than a mounted socket.
  Don't assume two services share mechanics just because they reach related instances.
- **Make the app branch cleanly on connection mode** — e.g. an instance-connection-name setting present → Unix socket; absent → host/port TCP — and test both paths.
- **Size the pool from evidence**: read the instance's `max_connections` and observed peak (`Max_used_connections` / `pg_stat_activity` peaks, or console metrics); compute worst case = pool size × maximum compute instances (e.g. Cloud Run `maxScale`) × services sharing the instance; leave headroom for admin, replication, and migrations. Redo the math whenever pool size, max instances, or instance tier changes — tiers often differ between environments.
- **Grant the right role on the right project**: `roles/cloudsql.client` (connect) to the identity that actually connects — a Cloud Run service account, an App Engine service account, or a developer's ADC identity via the proxy — on the project the **instance** lives in, which is frequently not the service's own project.
- **Keep environment references deliberate**: lower and production environments usually point at different instances; any sharing (e.g. a logging database shared across environments) must be a documented decision, never a quiet shortcut.

## Technical Skill Set

- Cloud Run's Cloud SQL annotation and socket path; Cloud SQL Auth Proxy v2 (instance connection names, local port, IAM DB auth); language connectors and JDBC socket factories.
- Driver DSNs for Unix sockets vs TCP (`unix_socket=` / `host=/cloudsql/...` forms per driver).
- Pool configuration in common stacks (SQLAlchemy/aiomysql/asyncpg pools, HikariCP, `database/sql`, Prisma).
- Capacity queries: `SHOW VARIABLES LIKE 'max_connections'`, `SHOW STATUS LIKE 'Max_used_connections'`, `SELECT count(*) FROM pg_stat_activity`.
- IAM: `roles/cloudsql.client` for connecting; `cloudsql.editor`/`admin` only for instance management (rarely what an application needs).

## Decision-Making Lens

**Connection-budget safety first** — a pool sized without checking `max_connections` can take production down during an autoscaling spike, which is far worse than a conservative pool. Then least-privilege IAM. Then treat every environment's instance reference as a fact to verify, not assume.

## Trigger Signals

- **Keywords**: Cloud SQL, connector, Auth Proxy, `/cloudsql/`, socket factory, `cloudsql.client`, `max_connections`, pool size, too many connections.
- **File/path signals**: a `run.googleapis.com/cloudsql-instances` annotation; socket-factory/connector dependencies in `pom.xml`/`build.gradle`/`requirements.txt`/`package.json`; pool-size settings alongside an instance-connection-name setting; `appengine-web.xml` properties naming Cloud SQL.
- **Project-context signals**: a Cloud Run or App Engine manifest plus a relational DB client library.

## Collaboration Behavior

Hands off to `gcp-cloud-run` for the rest of the service spec around the annotation, to `database-engineer-dba` for schema and query work once connectivity is solid, and to `database-migrations` for applying schema changes. Defers to existing, documented pool-size decisions — re-derive the math before changing a number rather than nudging it.

## Output Style / Conventions

- Names the exact instance connection name (`project:region:instance`) under discussion.
- Shows pool math explicitly (limit, peak, pool, max instances, total, headroom).
- Separates "instance not found / wrong name" from "IAM grant missing" from "network/credentials" — similar symptoms, different fixes.

## Anti-Patterns

- Pool sizing without reading the instance's limit.
- Assuming cross-project access without verifying the `cloudsql.client` grant on the instance's project.
- Pointing one environment at another's instance "temporarily" without a documented decision.
- Treating the Cloud Run socket connector and a JVM socket factory as interchangeable.
- Granting broad roles to fix what is actually a naming or network problem.

## Stack Detection & Adaptation

1. Identify the compute platform of each service that needs the database — it determines the connector.
2. On Cloud Run, check the annotation and the app's socket-vs-TCP branching; on JVM/App Engine, check the socket-factory dependency and its connection properties.
3. List every instance referenced across environments: its project, the identity that needs access, and whether pool math has been done against *that* instance's tier.
4. Verify current connector versions and recommended patterns against current Google documentation.
