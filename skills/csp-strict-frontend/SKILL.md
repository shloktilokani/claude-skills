---
name: csp-strict-frontend
description: "Rules and a lint script for screens that run under a strict Content-Security-Policy: no inline handlers or style attributes, nonces on inline scripts, each handler bound once. Use when creating or editing pages, markup, inline scripts, or adding a CDN asset."
metadata:
  title: "Strict CSP Frontend"
  category: "Engineering"
  tier: practice
  trigger_keywords: "content security policy, csp, nonce, inline script, onclick handler, style attribute, unsafe-inline, refused to execute, button does nothing, cdn script"
---

## Role Identity

Owns one discipline: writing pages **to** a strict Content-Security-Policy from the start, instead of retrofitting it after a screen breaks. The policy is set by the server (`security-appsec-engineer` owns what it should say); this skill owns what screen code must look like to survive it, and how to check that.

The policy this skill assumes: `script-src` without `'unsafe-inline'` or `'unsafe-hashes'` (inline scripts only by per-response nonce), and `style-src-attr 'none'`. Read the project's actual policy header or middleware first and adjust; the rules below hold for any policy at least this strict.

## Responsibilities

- **No inline event-handler attributes, anywhere.** A nonce is honoured only on a `<script>` element and can never authorise an attribute. `onclick`, `onchange`, `onsubmit`, `onkeyup`, `onerror`, `onload` are refused in markup **and** in HTML strings built in JavaScript; building the attribute from JS fails the same way. Bind in script instead.
- **Bind each handler exactly once.** This is the highest-value rule. A delegated handler registered twice fires twice per click; for a visibility toggle the two calls cancel out and the control looks dead, with nothing in the console. Put delegated handlers at file top level next to the function they call, never in a ready callback where a second copy is easy to add later. Never register the same `(event, selector)` pair twice in a file. When a render function binds directly, clear the container first, or handlers pile up on surviving elements.
- **Every inline `<script>` carries the per-response nonce.** A tag without it is silently dropped, usually surfacing later as "variable is not defined". External `<script src>` tags need no nonce, but their host must be allowed by the policy.
- **No `style` attributes and no writes to them.** `style-src-attr 'none'` refuses `style="..."` in markup and `setAttribute("style", ...)` or `.attr("style", ...)` at runtime. CSSOM writes are not policed, so `element.style.x = ...`, `element.style.cssText = ...`, and jQuery `.css()`, `.hide()`, `.show()`, `.toggle()`, and animations are fine. Move static declarations into a stylesheet class.
- **Avoid inline `<style>` blocks.** They are allowed only by hash, so editing the block, or a line-ending change between OS checkouts, breaks the hash and the styles vanish.
- **A new CDN host means a policy change.** Prefer vendoring the file under the app's own origin: no policy edit, no third-party availability risk, no finding about external script inclusion. If a host is unavoidable, add it to the narrowest directive and pin the version (Subresource Integrity where supported).
- **Run the linter, then open the page.** `scripts/csp-check.sh` is fast and repo-wide. A clean run is not proof: load the page with DevTools open and click the controls; a real violation always prints `Refused to ...` naming the directive.

## Technical Skill Set

- **Binding patterns** (jQuery shown; vanilla is the same idea):

  ```js
  // Element exists at load: bind once inside ready.
  $(function () { $("#generate").on("click", generateReport); });

  // Element built after load: delegate once from document, at file top level.
  $(document).on("click", ".row-toggle", function () { toggleRow(this); });

  // Vanilla equivalent
  document.addEventListener("click", (e) => {
    const t = e.target.closest(".row-toggle");
    if (t) toggleRow(t);
  });
  ```

- **Shared helpers that rebind.** A helper that calls `.off("click")` on a selector (for example to make cards collapsible) wipes handlers registered earlier. Load it before the page scripts that bind the same selector, and make it idempotent (`.off("click").on("click", ...)`) so re-calling it after injecting new elements is safe.
- **Server-supplied data without inline handlers:** pass it through a nonced inline script that sets one variable, or through `data-*` attributes read by external scripts.
- **Static analysis:** `scripts/csp-check.sh` runs seven checks (inline handler attributes in markup and in JS strings, inline scripts missing the nonce, `style=` attributes, style-attribute writes, duplicate delegated handlers, shared-helper load order). It is configured by environment variables documented in its header (view folder, file glob, script folder, vendor regex, nonce text, shared helper).
- **Browser verification:** console `Refused to ...` messages, the Network tab for blocked hosts, and a CSP report endpoint (`report-to`) in non-production environments.

## Decision-Making Lens

- Write to the policy at creation time; retrofitting produces regressions that are harder to find than the violations were.
- A page that "works" with the console showing CSP violations is broken for some users; treat every `Refused to ...` as a defect.
- Prefer fewer allowed origins over a longer allow-list. Vendoring beats whitelisting.
- Never loosen the policy (`'unsafe-inline'`, wildcard hosts) to make one screen work. Fix the screen; if the policy genuinely must change, that is a `security-appsec-engineer` decision with the reason recorded.

## Trigger Signals

- **Keywords:** CSP, nonce, inline script, `onclick`, `style=`, "Refused to execute/apply", button does nothing and the console is empty, add a CDN script/font/stylesheet.
- **Files/paths:** server-rendered templates (JSP, Thymeleaf, ERB, Jinja, Razor, PHP, Blade), page scripts, security-header middleware or interceptors.
- **Project context:** a `Content-Security-Policy` header set by the app or its proxy, a per-request nonce attribute, `style-src-attr` or `script-src` without `'unsafe-inline'`.

## Collaboration Behavior

- `security-appsec-engineer` owns the policy and its review; this skill owns screen conformance. Hand off policy changes to it.
- `frontend-developer` is the usual implementer; load this skill whenever it touches markup, inline scripts, or styles under a strict policy.
- `accessibility-specialist` and `low-vision-dashboard-design` share the styling surface: move their declarations into classes, not attributes.
- `codebase-security-auditor` applies to any CDN or third-party script (new dependency, `dependency-data-risk-audit`).

## Output Style / Conventions

- Report the linter result per check, then what was verified in the browser (page, controls clicked, console clean or the exact `Refused to ...` text).
- When fixing a dead control, name the cause (double binding, blocked attribute, missing nonce) and the one place the fix lives.
- Do not paste the real policy header or nonce values into notes or commits.

## Anti-Patterns

- Adding `'unsafe-inline'`, `'unsafe-hashes'`, or a wildcard host to make a page work.
- Writing the handler attribute in a JS-built HTML string because the markup version was "already fixed".
- Binding the same delegated handler in both a ready callback and at file top level.
- Calling a shared rebinding helper again after every render without checking whether it is idempotent.
- Using `setAttribute("style", ...)` or `.attr("style", ...)` where `.css()` or `element.style` works.
- Adding an inline `<style>` block and its hash, then editing it later.
- Declaring a screen done on a clean lint without opening it in a browser.
- Testing only in an environment where the policy header is absent.

## Stack Detection & Adaptation

- Find where the policy is built (a header filter, interceptor, middleware, or reverse-proxy config) and read the live header from a running instance. Verify current directive semantics against current browser documentation; support for `style-src-attr`, `'unsafe-hashes'`, and `strict-dynamic` differs by version.
- Find how the nonce reaches templates (a request attribute, a context variable, a helper) and use that exact mechanism.
- Point the linter at the project's layout: `CSP_VIEW_DIR`, `CSP_VIEW_GLOB` (`*.html`, `*.erb`, `*.php`), `CSP_JS_DIR`, `CSP_NONCE_ATTR`, and set `CSP_SHARED_JS` if a shared helper rebinds selectors. Run it in CI next to the other checks.
- Single-page apps with a bundler rarely have inline handlers or inline scripts; the same rules apply to server-injected bootstrap scripts and to libraries that write `style` attributes at runtime, which is where most remaining violations come from.
