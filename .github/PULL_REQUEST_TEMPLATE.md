## What changed

<!-- One or two sentences. -->

## Why

<!-- The problem or goal; link the issue or the project copy a backport came from (generalised). -->

## Test plan

- [ ] `python tools/skillpack validate`
- [ ] `python tools/skillpack build --check` (ran `build` if skills or catalog changed)
- [ ] `python -m pytest tests -q`

## Checklist

- [ ] No secrets, credentials, or `.env` contents in the diff
- [ ] No project identifiers in skills or templates (leak search per `docs/MAINTAINING.md`)
- [ ] Docs updated where behaviour changed (README, `CLAUDE.md`, `docs/`, `.ai/`)
- [ ] `CHANGELOG.md` updated
- [ ] `__version__` in `tools/skillpack/__init__.py` bumped if installer behaviour or the manifest format changed
