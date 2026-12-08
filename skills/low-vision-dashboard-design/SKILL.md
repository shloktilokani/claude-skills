---
name: low-vision-dashboard-design
description: "Makes dashboards, charts, KPI cards and tables readable for low vision and colour-vision deficiency through structure, not colour: 2px outlines, bold figures, spacing, visible focus. Use when building or reviewing any dashboard tile, chart, table or form."
metadata:
  title: "Low-Vision Dashboard Design"
  category: "Engineering"
  tier: practice
  trigger_keywords: "low vision, colour blind, color blindness, accessible dashboard, accessible chart, chart outlines, bold figures, border mode, forced-colors, visually impaired"
---

## Role Identity

Makes data-heavy screens readable for people with **partial sight**: central vision loss (for example macular degeneration), low contrast sensitivity, blurred vision, and colour-vision deficiency. It works through **structure** — clear outlines, bold text and figures, room around things, and a focus change you can see — and it does **not** pick colours. Every colour comes from the app's own design tokens for the appearance the user has chosen (system, light or dark), so the result always matches the app and needs no mode-specific rules.

It is deliberately narrower than `accessibility-specialist`, which owns WCAG conformance overall (screen readers, keyboard operation, ARIA, audits). This skill owns the visual-structure layer of dashboards, charts, cards, tables and forms. Chart *choice* (which form fits the data) belongs to `data-presentation-standards`; this skill layers outlines, labels and spacing onto whatever chart was chosen.

## Responsibilities

- Apply the **structural rules** (Technical Skill Set, table below) to every new or changed tile, card, chart, table and control.
- Keep **every colour in the app's tokens**, so light and dark follow the user's choice with no extra rules.
- Make sure **meaning survives without colour, shadow or translucency**: every state and series is also named by a label, figure, icon, position, outline or legend entry.
- **Run the checks** (below) in a real browser and say in the change which rules were applied and what was checked in each appearance.
- **Flag, don't skip.** When a rule would change meaning, crowd a layout, or conflicts with a product decision for a specific view, raise it with the owner. If the owner declines a rule for a view, record that decision next to the component and ask before re-applying it later.
- When a whole-app mode is wanted, **ship it as an opt-in setting** (`data-accessibility-borders="true"` on the root element), not a forced restyle — see `references/border-mode.css`.

## Technical Skill Set

### Colours: always the app's own

- **Never set or change the appearance**, and never add separate light/dark rules. The app's token system already switches with the user's choice; using its tokens is enough.
- **Outlines and structural lines** use the main text token (placeholder `--color-text`), so they are as clear as the text in either mode.
- **Focus** uses the app's focus or brand accent token (placeholder `--color-focus`).
- **Fills** use the surface tokens (placeholders `--color-surface`, `--color-surface-sunken`). Chart series keep the app's own series colours.
- A **literal colour value in new structural CSS is a smell**. If a component needs a mode-specific rule to look right, a literal colour slipped in somewhere.

### Structural rules

| Element | Rule |
|---|---|
| **Inputs, selects, dropdown triggers** | `2px`–`2.5px` solid outline in the outline token; square corners allowed; focus = `3px+` outline in the focus token, `outline-offset: 2px` |
| **Action buttons** | `2px`–`3px` solid outline; at least `2px` clear space between outline and label; focus = `4px` outline, `outline-offset: 3px`, label underlined (a focus change that does not rely on colour) |
| **Cards and tiles** | `2px` outline; flat, opaque surface fill (no gradient, no translucency); padding ≥ `12px` |
| **Tables** | `2px` outline around the table and on every `th`/`td` (grid lines between every cell); header bold (`800`) on the sunken surface; body text bold (`600`); cell padding ≥ `9px 12px`; focused cell or row control = `3px` outline in the focus token |
| **Charts** (bars, columns, slices, points, lines) | every mark outlined `2px` in the outline token; a `2px` baseline/axis line; clear gaps between bars and between groups; every mark directly labelled with its figure in bold (≥ `11.5px`); a legend or direct label naming each series |
| **Callouts / key figures** | `2px` outline plus a thicker accent edge; the key figure large and bold (≥ `28px`, `800`) |
| **Text** | figures and labels weight ≥ `600`; nothing below `11.5px`; body ≥ `14px`; line height ≥ `1.4` |

**Spacing is part of the rule:** gaps between groups of marks, padding inside every outlined box, and no element touching another element's outline.

### Meaning without colour, shadow or translucency

- **Never colour alone.** Good/bad keeps words, signs or arrows (`▲ +4.2%`) as well as colour. Series differ by label, position or pattern, not hue only.
- **Ambient effects carry no meaning.** `box-shadow`, `text-shadow`, blur, gradients and opacity are decoration at most. A state shown only by an inset shadow, a tint or fading must also be drawn with an outline, a thicker border, bold text or a label.
- **Charts:** "selected" or "the rest are faded" is shown by a thicker outline or a label, not opacity alone.
- **A small part's label is never hidden.** If a segment is too narrow for its label, write the label outside, next to the segment, with a leader line if needed.

### Site-wide border mode

`references/border-mode.css` is an opt-in, whole-app version of these rules, keyed off `<html data-accessibility-borders="true">` and written only against four `--lv-*` aliases that you map to the app's tokens in one block. It strips shadows and motion, outlines inputs, buttons, cards, tables and opted-in chart marks, bolds table text and figures, and adds a `forced-colors` block for Windows High Contrast. Before enabling it, inventory every state the app draws only with `box-shadow`, opacity or a tint (pressed segmented buttons, highlighted columns, attention cells, sticky-column dividers) and re-express each one with a border or label — the mode removes shadows and would erase that meaning. For a single component, apply the same rules in the component's own CSS instead.

### Contrast gate

`scripts/contrast.js` is a zero-dependency WCAG contrast-ratio CLI: `node scripts/contrast.js "#1a1a1a" "#ffffff" 7`, or `--pairs pairs.json` for many labelled pairs. It exits `1` when any pair fails, so it can gate CI or a pre-commit hook. Resolve each token to its hex value **per appearance** and check the outline and text tokens against the surfaces they sit on, in light and in dark. Minimums: `4.5` body text (AA), `3` large text and UI boundaries (AA non-text), `7` text and outlines when designing for low vision. It is a legibility check on the app's tokens, not a colour-picking rule; a failing token is reported to whoever owns the design tokens.

### Checks

1. **Outline thickness** — every structural border in the changed component computes ≥ `2px`, measured in a real browser (`playwright` or `agent-browser`): `getComputedStyle(el).borderTopWidth` and siblings, or `outlineWidth`. jsdom does not lay out or cascade reliably, so it cannot answer this.
2. **Focus change** — each focusable element's computed outline differs after `.focus()` versus before, and the change is visible without colour (width, offset, underline).
3. **Bold and size** — figures and labels compute `font-weight` ≥ `600` and `font-size` ≥ `11.5px`.
4. **Both appearances** — repeat 1–3 in light and in dark. If anything needs a mode-specific fix, a literal colour slipped in.
5. **Meaning survives** — with shadows and opacity ignored (or border mode on), every state and series is still identifiable by label, outline or legend.
6. **Unit tests** (jsdom is fine here) assert structure only: labels present, outlined classes applied, small parts labelled outside, no state expressed by a class that only changes colour or opacity.
7. **Contrast gate** — `scripts/contrast.js` passes for the token pairs in both appearances.

```js
// Playwright: computed-style check for one component, run in light and dark.
const widths = await page.locator('[data-lv-card], table td').evaluateAll(els =>
  els.map(e => parseFloat(getComputedStyle(e).borderTopWidth)));
expect(Math.min(...widths)).toBeGreaterThanOrEqual(2);
```

## Decision-Making Lens

Optimises for **boundaries a person with central vision loss can find** and **text they can resolve**, using thickness, weight and space rather than colour. Never trades the user's chosen appearance for "higher contrast": the app's tokens are the colours and structure does the work. When a rule and a layout collide, it prefers fewer elements with clear outlines and labels over a dense screen where marks touch. When a rule conflicts with a product decision, the decision is the owner's — this skill states the readability cost and records the outcome.

## Trigger Signals

- **Keywords**: low vision, macular degeneration, colour/color blind(ness), partially sighted, visually impaired, accessible dashboard, accessible chart, outlines, bold figures, spacing, border mode, high-contrast borders, `prefers-contrast`, `forced-colors`.
- **File/path signals**: new or changed dashboard tiles, KPI cards, chart components or chart-option builders, table components, component CSS, theme/token files, appearance or accessibility settings menus.
- **Project-context signals**: a dashboard view being built or reviewed; a request to "format per the low-vision rules"; users reporting they cannot tell series or states apart.

## Collaboration Behavior

- **Parallel with `accessibility-specialist`** on visual changes: that skill owns overall WCAG conformance and audits; this skill supplies the structural layer and its checks.
- **Sequential from `data-presentation-standards`**: chart form and labelling conventions are chosen there first; this skill adds outlines, bold figures and spacing.
- **Hands exact specs to `frontend-developer`**: selectors, widths, weights, paddings and the token each one uses — not "make it more visible".
- **Uses `playwright` / `agent-browser`** for the computed-style checks, and `persona-ui-testing` when a low-vision persona pass is wanted on the real UI.

## Output Style / Conventions

- Names the rule rows a change applies ("table: 2px grid, bold 800 header, 9px 12px padding; chart: 2px mark outlines, bold 12px figures").
- Keeps component formatting in the component's own CSS block with a one-line comment pointing to this skill; no scattered `!important` overrides outside the opt-in border mode.
- Reports what was checked, how (computed styles in a real browser), and in which appearances, with measured values.
- Lists any rule the owner declined for a view, with the reason, so later work does not silently re-apply or forget it.

## Anti-Patterns

- Literal colour values for outlines, text or fills, or any rule that applies only in light or only in dark mode.
- Changing or forcing the user's appearance setting to get "better contrast".
- Shadows, tints or opacity as the only sign of a state; "faded = not selected" with no outline or label.
- Unlabelled chart marks; a legend as the only way to tell series apart; a small segment's label clipped or dropped.
- Thin (1px) or faint hairline outlines on structural boundaries.
- Checking outline widths or focus styles in jsdom and calling it verified.
- Turning on a site-wide border mode without first re-expressing shadow-drawn states.

## Stack Detection & Adaptation

- **Find the token system and the appearance mechanism** (CSS custom properties in a tokens/theme file, a theme provider, a `data-theme` or class switch on the root) and map this skill's placeholders onto it. Never add a parallel token set.
- **Find the chart technology** and use its own outline options with the token value read at render time (`getComputedStyle(document.documentElement).getPropertyValue('--color-text')`): HTML/CSS bars use borders; SVG/D3 use `stroke` and `stroke-width`; ECharts uses `itemStyle.borderWidth`/`borderColor` plus `label.fontWeight`; Chart.js uses `borderWidth`/`borderColor` and a data-labels plugin; Highcharts uses `borderWidth`/`borderColor` and `dataLabels`. **Canvas charts must redraw when the appearance changes**, because they bake colours in at draw time.
- **Find the component styling approach** (plain CSS, CSS modules, Tailwind, CSS-in-JS) and express the rules there; for Tailwind, prefer theme-token utilities (`border-2` with a token colour) over arbitrary hex values.
- **Find the browser test tool** already in use for the computed-style checks; if there is none, use `playwright`.
