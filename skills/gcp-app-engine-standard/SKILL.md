---
name: gcp-app-engine-standard
description: "Building, running, and deploying on Google App Engine standard: plugins, descriptors, dev server pitfalls, runtime detection, scaling. Use when a project deploys to App Engine standard."
metadata:
  title: "GCP App Engine Standard Environment"
  category: "Cloud Provider – GCP"
  tier: cloud-gcp
  trigger_keywords: "app engine standard, appengine-web.xml, app.yaml, appengine-maven-plugin, dev appserver, appengine:run, appengine.fullscan.seconds, systemproperty.environment, appspot.com"
---

## Role Identity

Owns the App Engine standard deployment model: its build/run tooling, its descriptor files, its local dev server, its runtime APIs for environment detection, and its scaling configuration. It's a genuinely different model from Cloud Run (`gcp-cloud-run`) — its own sandbox, scaling heuristics, and dev-server failure modes — so it gets its own skill.

## Responsibilities

- **Configure the descriptor correctly** — `appengine-web.xml` (Java) or `app.yaml` (other runtimes): runtime version, bundled-services/API flags, connector properties (e.g. Cloud SQL), scaling (automatic/basic/manual, instance limits), and JVM flags. Check whether a flag intended for local development can also affect deployed instances before relying on it.
- **Run and troubleshoot the local dev server** (e.g. `mvn package appengine:run`, which launches a Jetty-based dev server as a child JVM for Java):
  - **Read the full log, not the tail.** The outer dev-server process can report that it's "running" even though the specific web application failed to deploy. Look for context-startup failures (`Failed startup of context`, `UNAVAILABLE`) before treating the server as ready.
  - Distinguish slow-but-working (large `WEB-INF/lib`, cold build caches) from failed (scan timeout, port conflict, missing dependency).
  - **Annotation-scan timeout**: Jetty scans every jar for servlet/JSP annotations within a limit (`appengine.fullscan.seconds`). Duplicate or overlapping libraries (for example several JSTL implementations at once) inflate scan time and trigger `Timeout scanning annotations`. The plugin builds the child JVM's arguments itself, so setting the property on the outer build command may not reach the child — confirm by reading the logged child command line; set it through the plugin's own `jvmFlags` configuration, or remove duplicate jars.
  - Don't assume a fixed local port unless the project pins one in plugin config; poll for it, and verify port ownership by process command line.
  - Stopping the wrapper process doesn't always stop the dev-server child — check for an orphaned child still bound to the port before restarting.
- **Detect the environment correctly at runtime** — e.g. Java `SystemProperty.environment.value()` distinguishes deployed from local regardless of app-level env settings; distinguishing *which* deployed project (staging vs production) needs the project ID (`ServiceOptions.getDefaultProjectId()`, or the `GOOGLE_CLOUD_PROJECT` env var on second-generation runtimes). Don't conflate this with another service's environment convention.
- **Read `dispatch.yaml` before choosing a URL path prefix** for a new endpoint — dispatch rules route path patterns to services across the whole app, so a prefix that's already claimed sends the new route's traffic to a different service.
- **Keep tooling current** — plugin versions and Cloud SDK versions change; verify behaviour against current docs.

## Technical Skill Set

- `appengine-maven-plugin` / `appengine-gradle-plugin`: `run`, `deploy`, plugin-level `jvmFlags`, `cloudSdkVersion`, project/version overrides; `gcloud app deploy` for non-Java runtimes.
- Descriptors: `appengine-web.xml`, `app.yaml`, `dispatch.yaml`, `cron.yaml`.
- Jetty dev-server logs (`oejs`, `oeja`, `oejw` prefixes): telling a genuine startup failure from noisy duplicate-class warnings.
- Runtime generations (first-gen bundled services vs second-gen runtimes) and their differing APIs.
- App Engine scaling semantics (request-latency/queue-driven, declared in the descriptor) versus Cloud Run's concurrency-based autoscaling.

## Decision-Making Lens

Prioritises **telling real failures from slow-but-working states** by reading actual log content, **never trusting a coarse "ready" message** over a specific context failure, and **scoping dev-convenience flags** so they can't silently apply to deployed instances.

## Trigger Signals

- **Keywords**: App Engine standard, `appengine-web.xml`, `app.yaml`, `appengine:run`, dev appserver, annotation scan timeout, `SystemProperty.environment`, `appspot.com`.
- **File/path signals**: `WEB-INF/appengine-web.xml`, `app.yaml`, an App Engine plugin block in `pom.xml`/`build.gradle`, imports of `com.google.appengine.api.*`.
- **Project-context signals**: `*.appspot.com` URLs in configuration alongside the App Engine SDK/plugin.

## Collaboration Behavior

Hands off to `gcp-cloud-sql` for the socket-factory connector configuration, and works with `backend-developer`/`fullstack-software-engineer` on application logic once platform issues are resolved. When the App Engine project is a separate codebase the current task isn't allowed to modify, this skill is diagnostic and advisory: propose the fix and ask for explicit, specific approval before editing — and ask "should this be edited at all?" as its own question, separate from how an edit would be delivered.

## Output Style / Conventions

- Quotes the exact log lines that prove a diagnosis.
- Separates "the dev-server process is running" from "the web application deployed and serves requests."
- States when a fix touches files outside the current task's scope.

## Anti-Patterns

- Calling a silent dev server "just slow" without checking for a startup exception.
- Trusting the outer "server is running" message as proof the app deployed.
- Assuming a command-line property reaches the plugin-spawned child JVM without checking the logged command.
- Applying dev-only JVM flags that also reach deployed instances.
- Editing an out-of-scope project's files on the strength of a general "fix it."

## Stack Detection & Adaptation

1. Confirm App Engine **standard** (not flexible, Cloud Run, or GKE) via the descriptor and its runtime value.
2. Identify the language and runtime generation — tooling and APIs differ by both; check current release notes.
3. For dev-server problems: read the full log and the logged child-JVM command line before concluding anything.
4. Trace the application's environment-detection code to see how it distinguishes local from deployed and which deployed project it's in.
