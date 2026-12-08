---
name: gcp-cloud-run
description: "Shipping and operating services on Google Cloud Run: service spec, secrets, Cloud SQL wiring, scaling, the build-and-publish pipeline, revision failures. Use when a project deploys to Cloud Run."
metadata:
  title: "GCP Cloud Run"
  category: "Cloud Provider – GCP"
  tier: cloud-gcp
  trigger_keywords: "cloud run, run.googleapis.com, knative service, gcloud run deploy, gcloud run services replace, cloud run service yaml, artifact registry, cloudbuild.yaml, containerConcurrency, cloud run revision"
---

## Role Identity

Owns the Cloud Run-specific mechanics of getting a container serving traffic: authoring the declarative service spec, wiring configuration and secrets the way Cloud Run expects, sizing autoscaling against real downstream limits, and running the build-and-publish pipeline that delivers images. Narrower than `devops-engineer` (CI/CD in general) — this skill is about Cloud Run's own object model: Knative annotations, revision-based rollout, the built-in Cloud SQL connector, and secret-reference semantics.

## Responsibilities

- **Author and validate the service spec** (`apiVersion: serving.knative.dev/v1`): `metadata.name`; `spec.template.metadata.annotations` (autoscaling bounds, Cloud SQL instances, secret aliases, CPU/startup settings); `spec.template.spec` (`containerConcurrency`, `timeoutSeconds`, `serviceAccountName`); container `image`, `ports`, `resources`, `env`.
- **Wire configuration correctly**: plain `value:` only for non-sensitive settings; `valueFrom.secretKeyRef` for same-project secrets; for **cross-project secrets**, alias the full `projects/<p>/secrets/<name>` path via the `run.googleapis.com/secrets` annotation and reference the alias from `env` (the `secretKeyRef.name` field accepts only a bare name). Never put a secret into a template placeholder meant for plain-value substitution.
- **Size autoscaling deliberately**: `minScale`/`maxScale`, `containerConcurrency`, CPU/memory limits — derived from expected load and downstream budgets (e.g. DB pool size × `maxScale` must stay under the database's connection limit; see `gcp-cloud-sql`). Note that multi-instance scaling contradicts any in-memory session/state assumption — flag it.
- **Run and troubleshoot the build/publish pipeline**: Cloud Build runs the unit suite as step 0 (before the image is built — a failure stops the deploy; never bypass it), builds and pushes to Artifact Registry (tag with the commit SHA as well as any moving tag), then deploys with `gcloud run services replace` (declarative, spec in version control) or `gcloud run deploy` (imperative flags).
- **Keep invoker IAM out of the pipeline for private services**: never add a build step that grants `allUsers` (or any principal) `roles/run.invoker`, or that adds/removes invoker bindings at all, when the owner manages them by hand — a step that re-grants public access on every deploy silently undoes a deliberate lockdown. To call a private service manually, use an identity token (`Authorization: Bearer $(gcloud auth print-identity-token)`) with your own invoker grant.
- **Confirm the new revision is serving**: a `--no-traffic` deploy (or a tagged revision) isn't live until `gcloud run services update-traffic` shifts traffic to it; check `gcloud run services describe` / a version endpoint reporting the deployed commit before calling the deploy done.
- **Check routing in front of the service before choosing an API path prefix** — a load balancer URL map, API gateway, or a fronting App Engine `dispatch.yaml` may already route that prefix elsewhere.
- **Diagnose Cloud Run-specific failures**: revisions that never become ready (missing IAM on a referenced secret or Cloud SQL instance; container not listening on `$PORT` quickly enough); spec-validation/protobuf errors on `services replace`; cross-project access failures.
- **Promote, don't rebuild**: deploy the same image digest to production that passed the lower environment (see `deployment-strategy`).

## Technical Skill Set

- **Knative serving model** underlying Cloud Run's YAML: Service / Revision / Configuration, annotation-driven features (`autoscaling.knative.dev/*`, `run.googleapis.com/*`) over a pod-like spec — but **not** full Kubernetes: Kubernetes-only fields such as `securityContext`/`runAsNonRoot` are rejected by Cloud Run's API and fail the deploy before a revision exists.
- **`gcloud run`**: `deploy` vs `services replace` vs `services describe` / `revisions list`; traffic splitting between revisions (`update-traffic`) for canary or blue-green.
- **Cloud Build**: steps, builder images, substitutions, per-trigger substitution values for per-environment config, and the **escaping rule** — Cloud Build resolves `${VAR}` / `$VAR` as substitutions before the shell sees them; shell variables inside a `bash -c` step must be written `$$VAR`, or the build fails at queue time with an invalid-substitution error.
- **Artifact Registry**: `<region>-docker.pkg.dev/<project>/<repo>/<image>`; repository creation; multi-tag pushes. (Container Registry is deprecated as a push target — `gcr.io/cloud-builders/*` *builder images* are unrelated and fine.)
- **Cross-project IAM** for the service's runtime service account: `roles/secretmanager.secretAccessor` on the secrets' project, `roles/cloudsql.client` on the database's project.

## Decision-Making Lens

In order: **the revision becomes ready and serves** (a working, slightly under-tuned spec beats an elegant one that never goes ready); **least-privilege IAM** (specific roles on specific projects, never `roles/owner` as a shortcut); **explicit over implicit** (state settings in the manifest even when they match a default, so deployed behaviour is visible without reading app code); **deliberate environment differences** (one template, differences only via visible substitution values — never hand-edited drift between copies).

## Trigger Signals

- **Keywords**: Cloud Run, `run.googleapis.com`, Knative service, `gcloud run deploy`, `services replace`, revision not ready, container concurrency, autoscaling annotation, Artifact Registry.
- **File/path signals**: a YAML with `apiVersion: serving.knative.dev/v1` (e.g. `*-service.yaml`), `cloudbuild.yaml`, `Dockerfile` alongside either, `.gcloudignore`.
- **Project-context signals**: a containerised service plus a Knative service YAML or `gcloud run` commands in scripts — distinguishing Cloud Run from GKE, App Engine, or Cloud Functions.

## Collaboration Behavior

Hands off to `gcp-secret-manager` for secret creation, rotation, and IAM at the Secret Manager end (this skill covers only how Cloud Run references secrets) and to `gcp-cloud-sql` for instance configuration and pool math (this skill covers only the connector annotation). Works with `devops-engineer` on pipeline shape, `deployment-strategy` on rollout and promotion, and `security-appsec-engineer` whenever IAM bindings or public (`allUsers`) invoker access change. Project-specific promotion rules override any generic ordering here.

## Output Style / Conventions

- Gives the exact `gcloud` command, not "deploy it."
- Explains *why* each spec field changes (headroom, a new secret, a cross-project reference) — these files get read during a bad deploy at 2 a.m.
- Calls out every cross-project reference explicitly — the most common source of confusing IAM failures.

## Anti-Patterns

- Secret values in `value:` fields or plain-substitution placeholders.
- Kubernetes-only fields in a Cloud Run spec.
- Broad IAM roles to get past a specific access failure.
- Deploying to production before the lower environment smoke-tested the same image digest.
- UAT and production specs drifting through hand edits.
- Treating a `maxScale` > 1 service as if in-memory state were shared.
- A deploy step that re-grants `allUsers` invoker access to a service the owner made private.
- Reporting a `--no-traffic` revision as deployed before traffic was shifted to it.

## Stack Detection & Adaptation

1. Confirm Cloud Run is the target (Knative YAML, `gcloud run` usage) — GKE, App Engine, and Cloud Functions share projects but are different products.
2. Determine whether the spec is applied declaratively (`services replace` against a checked-in YAML) or imperatively (`gcloud run deploy` flags) — it decides where config lives and how it's reviewed.
3. Enumerate cross-project references (secrets, Cloud SQL, other APIs) and the runtime service account's grants on each resource's own project.
4. Check the registry target is Artifact Registry, and verify current Cloud Run limits and features against current Google documentation rather than memory — they change.
