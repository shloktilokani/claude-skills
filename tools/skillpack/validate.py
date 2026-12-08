"""Library checks: the Agent Skills spec plus this library's own conventions."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from .model import Catalog, Skill
from .trees import NOTES_BEGIN, TAILOR_BEGIN, has_marker, strip_library_notes

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SPEC_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
# Claude Code-specific fields that vendored third-party skills may carry; tolerated only there.
CLAUDE_FIELDS = {"argument-hint", "arguments", "disable-model-invocation", "user-invocable", "model", "effort",
                 "context", "agent", "hooks", "paths", "shell", "when_to_use", "disallowed-tools", "hidden"}
REQUIRED_META = ("title", "category", "tier")
# Backticked kebab-case tokens that look like skill names must resolve to a skill (or be whitelisted in the
# catalog). Two-part names only count with a job-title ending (`backend-engineer`); longer names also count
# with practice-style endings (`secrets-and-config-hygiene`). Tool names like `pip-audit` are not flagged.
ROLE_REF_RE = re.compile(
    r"`([a-z0-9]+(?:-[a-z0-9]+)*-(?:engineer|developer|manager|specialist|architect|writer|scientist|maintainer|"
    r"expert|drafter|cleaner|namer|visualizer|auditor))`")
LONG_REF_RE = re.compile(
    r"`([a-z0-9]+(?:-[a-z0-9]+)+-(?:checker|generator|standards|strategy|principles|guardrails|onboarding|"
    r"migrations|evaluation|hygiene|audit|testing|operations|setup|access|frontend|design|engineering|builder|"
    r"architecture|diagrams))`")
WHEN_RE = re.compile(r"\buse (?:when|for|on|first|before|after|whenever|only|it)\b", re.I)
PATH_REF_RE = re.compile(r"(?<![\w./-])([a-z0-9_]+(?:-[a-z0-9]+)*)/SKILL\.md")


@dataclass
class Report:
    skill: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _upstream_hash(skill: Skill) -> str:
    text = (skill.path / "SKILL.md").read_bytes().decode("utf-8")
    return hashlib.sha256(strip_library_notes(text).encode("utf-8")).hexdigest()


def check_skill(s: Skill, catalog: Catalog, known: set[str], strict: bool) -> Report:
    r = Report(s.folder, list(s.problems))
    if s.problems:
        return r
    tp = s.third_party
    # ---- name
    if s.folder in catalog.name_map:
        if not NAME_RE.fullmatch(s.export_name):
            r.errors.append(f"exported name '{s.export_name}' is not a valid Agent Skills name")
    else:
        name = str(s.fields.get("name") or "")
        if not name:
            r.errors.append("no `name` field (required by Codex/Cursor/Copilot)")
        elif not NAME_RE.fullmatch(name) or len(name) > 64:
            r.errors.append(f"name '{name}' is not a valid Agent Skills name (a-z, 0-9, single hyphens, <=64 chars)")
        elif name != s.folder:
            r.errors.append(f"name '{name}' does not match folder '{s.folder}'")
    # ---- description
    desc = s.description
    if not desc:
        r.errors.append("missing description")
    elif len(desc) > 1024:
        r.errors.append(f"description is {len(desc)} chars (spec max 1024)")
    elif not tp:
        if len(desc) > catalog.description_soft_limit:
            r.warnings.append(f"description is {len(desc)} chars (library soft limit {catalog.description_soft_limit}; "
                              "long descriptions crowd the agent's skill listing)")
        if not WHEN_RE.search(desc):
            r.warnings.append("description does not say when to use the skill ('Use when ...')")
    compat = s.fields.get("compatibility")
    if compat and len(str(compat)) > 500:
        r.errors.append("compatibility exceeds 500 chars")
    # ---- fields
    extra = sorted(set(s.fields) - SPEC_FIELDS - (CLAUDE_FIELDS if tp else set()))
    if extra:
        (r.errors if strict or not tp else r.warnings).append(f"non-spec top-level fields: {', '.join(extra)}")
    meta = s.fields.get("metadata")
    if meta is not None and not isinstance(meta, dict):
        r.errors.append("`metadata` must be a map of strings")
    for key in REQUIRED_META:
        if not s.metadata.get(key):
            r.errors.append(f"metadata.{key} is missing" + (" (set it in catalog.json third_party)" if tp else ""))
    tier = catalog.tier(s.tier) if s.tier else None
    if s.tier and tier is None:
        r.errors.append(f"metadata.tier '{s.tier}' is not defined in catalog.json")
    # ---- body
    body_lines = len(s.body.splitlines())
    if body_lines > 500:
        r.errors.append(f"body is {body_lines} lines (spec recommends < 500)")
    text = (s.path / "SKILL.md").read_bytes().decode("utf-8")
    if has_marker(text, TAILOR_BEGIN):
        r.errors.append("the master must not contain a project-tailoring block")
    if tier and not tp:
        headings = re.findall(r"^## (.+?)\s*$", s.body, flags=re.M)
        missing = [h for h in tier.required_sections if h not in headings]
        if missing:
            r.errors.append(f"missing required sections for tier '{tier.key}': {', '.join(missing)}")
    if tp:
        want = tp.get("upstream_sha256")
        got = _upstream_hash(s)
        if want and got != want:
            r.errors.append("vendored upstream text changed (outside the library-notes block). Put library "
                            "additions inside the library-notes block; if you re-vendored a newer upstream on "
                            f"purpose, set catalog.json third_party.{s.folder}.upstream_sha256 to {got}")
        if not has_marker(text, NOTES_BEGIN) and tp.get("requires_notes") == "true":
            r.warnings.append("third-party skill has no library-notes block")
    # ---- references
    for path in sorted(s.path.rglob("*.md")):
        content = path.read_bytes().decode("utf-8", errors="replace")
        rel = path.relative_to(s.path).as_posix()
        for ref in sorted(set(ROLE_REF_RE.findall(content)) | set(LONG_REF_RE.findall(content))):
            if ref not in known and ref not in catalog.external_skills and ref not in catalog.ignore_refs:
                r.errors.append(f"{rel}: reference to unknown skill `{ref}`")
        for ref in sorted(set(PATH_REF_RE.findall(content))):
            if ref not in known and ref not in catalog.external_skills and ref not in ("name", "skill-name", "my-skill"):
                if not ref.startswith(("gcp-<", "<")):
                    r.errors.append(f"{rel}: path reference to unknown skill '{ref}/SKILL.md'")
    return r


def validate(skills: list[Skill], catalog: Catalog, source: Path, strict: bool = False) -> tuple[list[Report], list[str]]:
    known = {s.folder for s in skills} | {s.export_name for s in skills}
    reports = [check_skill(s, catalog, known, strict) for s in skills]
    general: list[str] = []
    for d in sorted(p for p in source.iterdir() if p.is_dir()):
        if not (d / "SKILL.md").exists():
            general.append(f"error: folder '{d.name}' has no SKILL.md (only skill folders belong in {source.name}/)")
    for name in catalog.always_include:
        if name not in known:
            general.append(f"error: catalog always_include names unknown skill '{name}'")
    for name in catalog.third_party:
        if name not in known:
            general.append(f"error: catalog third_party names unknown skill '{name}'")
    owners: dict[str, list[str]] = {}
    for s in skills:
        for k in s.keywords:
            owners.setdefault(k.lower(), []).append(s.folder)
    for k, names in sorted(owners.items()):
        if len(names) > 1:
            general.append(f"info: trigger keyword '{k}' is shared by {', '.join(names)}")
    total = sum(len(s.description) for s in skills if not s.third_party)
    if total > catalog.description_total_budget:
        general.append(f"warning: first-party descriptions total {total} chars (budget "
                       f"{catalog.description_total_budget}); agents drop descriptions when the listing overflows")
    return reports, general
