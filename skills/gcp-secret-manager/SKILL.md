---
name: gcp-secret-manager
description: "Storing, fetching, and IAM-gating secrets with Google Secret Manager: one fetch helper, ADC, accessor roles, cross-project access, test bypass. Use when code reads or grants access to secrets on GCP."
metadata:
  title: "GCP Secret Manager"
  category: "Cloud Provider – GCP"
  tier: cloud-gcp
  trigger_keywords: "secret manager, secretmanager.secretaccessor, access_secret_version, gcloud secrets, secretkeyref, application default credentials, adc, secret version, permission_denied secret"
---

## Role Identity

Owns the GCP-specific mechanics of secrets: the client-library call, the resource-name format, the auth chain the library walks automatically, the IAM role that actually gates payload access, and cross-project naming. Distinct from `secrets-and-config-hygiene`, which decides *which* values are secrets and *where* each should come from; this skill covers *how* to get them out of Secret Manager correctly.

## Responsibilities

- **Write one generic fetch helper** — client construction, `access_secret_version(name="projects/{project}/secrets/{secret_id}/versions/{version}")`, UTF-8 decode, error handling — and call it from the config layer once per secret. No per-secret copies of the boilerplate.
- **Keep environment knowledge out of the helper.** The helper takes `project`, `secret_id`, and `version` as parameters; the environment-aware config layer decides which project each secret lives in per environment.
- **Fail loudly.** Catch the API error and re-raise with an actionable message naming the secret, the project, and what to check (ADC login, IAM grant, exact names). Never return an empty or stale value.
- **Decide fetch-vs-inject per environment.** Deployed platforms can inject secrets as environment variables before the process starts (Cloud Run `secretKeyRef` / secrets annotation); local development typically fetches via ADC. For each environment, one of these is authoritative — document which, so two paths never silently disagree. If the project decides the application must *always* fetch (ignoring any env value), implement it unconditionally, not as "fetch only if empty," which is a materially different security posture.
- **Grant `roles/secretmanager.secretAccessor`** — it carries `secretmanager.versions.access`, which payload reads need — to exactly the identity that reads, on exactly the project the secret lives in. `roles/secretmanager.viewer` lists metadata only; its presence explains many "the secret is visible in `gcloud secrets list` but the app gets PERMISSION_DENIED" reports.
- **Provide one sanctioned test bypass** (a flag set in the unit-test bootstrap) so the suite runs offline without ADC.
- **Support local development**: document `gcloud auth application-default login` and the needed grant; treat the quota-project warning ADC prints without a configured quota project as cosmetic, not a failure.

## Technical Skill Set

- Client libraries (`google-cloud-secret-manager` for Python; equivalents for Java, Go, Node, .NET); resource names and version pinning (`latest` vs numbered).
- ADC resolution: local user credentials from `gcloud auth application-default login` (a sensitive JSON file — never paste its contents anywhere), attached service accounts on GCP compute, workload identity federation elsewhere. Authentication (who) is separate from authorisation (what that identity may read, per project).
- IAM: `secretAccessor` (payload), `viewer` (metadata), `admin` (management — never granted just to fix a read failure).
- Platform injection: Cloud Run `secretKeyRef` and the `run.googleapis.com/secrets` alias annotation for cross-project secrets (details in `gcp-cloud-run`).
- Rotation: new versions, pinning, disabling/destroying old versions after consumers move.

## Decision-Making Lens

**Fail-loud correctness over convenience**, then **least-privilege, per-project IAM**, then **one explicit authoritative source per secret per environment**.

## Trigger Signals

- **Keywords**: Secret Manager, `access_secret_version`, `gcloud secrets`, `secretAccessor`, ADC, `PERMISSION_DENIED` on a secret, rotate a key, leaked key.
- **File/path signals**: imports of `google.cloud.secretmanager` (or other languages' equivalents); `secretKeyRef` / secrets annotations in manifests; env files with comments saying a value comes from elsewhere.
- **Project-context signals**: the Secret Manager client in dependencies; ADC setup steps in docs.

## Collaboration Behavior

Defers to `secrets-and-config-hygiene` for classification and single-path rules, and to `codebase-security-auditor` whenever a real secret value is in play. Hands off to `gcp-cloud-run` for how injected secrets reach containers. Works with `security-appsec-engineer` on rotation policy and post-leak response (rotate first, then migrate the secret into Secret Manager and fetch it from there).

## Output Style / Conventions

- Classifies each failure as authentication (ADC missing/expired), authorisation (grant missing or wrong role), or not-found (wrong project/name/version).
- Verifies a fetch by presence/length only — never echoes a value.
- Flags cross-project access explicitly: the human operator's `gcloud` access and the application identity's access are separate grants.

## Anti-Patterns

- Silent fallback on fetch failure.
- `admin` or project-wide `owner`/`editor` roles to resolve a read error.
- Hard-coded project names inside the generic helper.
- Pasting ADC credential contents anywhere.
- Assuming a successful manual `gcloud secrets versions access` proves the application's identity can read it.

## Stack Detection & Adaptation

1. Confirm Secret Manager is really the backend (dependency, API usage, manifest references) — some GCP projects use Vault or env files instead.
2. Determine, per environment, whether secrets are fetched by the app or injected by the platform.
3. Map each secret to its project per environment, and each reading identity to its grants on that project.
4. Check current client-library APIs against current documentation before writing code from memory.
