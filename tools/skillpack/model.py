"""Skills, the catalog, and loading them from the master library."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import SkillpackError
from . import frontmatter as fm

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = REPO_ROOT / "skills"

STANDARD_DIR = ".agents/skills"   # Agent Skills convention (Codex, Cursor, Antigravity, Gemini CLI, Copilot)
CLAUDE_DIR = ".claude/skills"     # Claude Code's project skills location


@dataclass
class Tier:
    key: str
    label: str
    intro: str
    required_sections: list[str]
    install: str  # "always" | "default"


@dataclass
class Catalog:
    tiers: list[Tier]
    always_include: list[str]
    name_map: dict[str, str]
    external_skills: list[str]
    third_party: dict[str, dict[str, str]]
    category_order: list[str]
    description_soft_limit: int
    description_total_budget: int
    ignore_refs: list[str] = field(default_factory=list)
    path: Path | None = None

    def tier(self, key: str) -> Tier | None:
        return next((t for t in self.tiers if t.key == key), None)

    @classmethod
    def load(cls, path: Path) -> "Catalog":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise SkillpackError(f"catalog not found: {path}") from None
        except json.JSONDecodeError as exc:
            raise SkillpackError(f"catalog {path} is not valid JSON: {exc}") from None
        tiers = [Tier(t["key"], t["label"], t.get("intro", ""), t.get("required_sections", []),
                      t.get("install", "default")) for t in data["tiers"]]
        return cls(tiers, data.get("always_include", []), data.get("name_map", {}),
                   data.get("external_skills", []), data.get("third_party", {}),
                   data.get("category_order", []), int(data.get("description_soft_limit", 300)),
                   int(data.get("description_total_budget", 16000)), data.get("ignore_refs", []), path)


@dataclass
class Skill:
    folder: str
    path: Path
    fields: dict[str, object]
    body: str
    catalog: Catalog
    problems: list[str] = field(default_factory=list)

    # ---- identity
    @property
    def export_name(self) -> str:
        return self.catalog.name_map.get(self.folder, self.folder)

    @property
    def third_party(self) -> dict[str, str] | None:
        return self.catalog.third_party.get(self.folder)

    @property
    def metadata(self) -> dict[str, str]:
        meta = self.fields.get("metadata")
        meta = dict(meta) if isinstance(meta, dict) else {}
        for key, value in (self.third_party or {}).items():  # catalog supplies metadata for vendored skills
            if key in ("title", "category", "tier", "routing", "trigger_keywords", "install"):
                meta.setdefault(key, value)
        return meta

    @property
    def description(self) -> str:
        return str(self.fields.get("description", "")).strip()

    @property
    def title(self) -> str:
        return self.metadata.get("title") or self.folder

    @property
    def category(self) -> str:
        return self.metadata.get("category") or "Other"

    @property
    def tier(self) -> str:
        return self.metadata.get("tier") or ""

    @property
    def routing(self) -> str:
        return self.metadata.get("routing", "")

    @property
    def keywords(self) -> list[str]:
        raw = self.metadata.get("trigger_keywords", "")
        return [k.strip() for k in raw.split(",") if k.strip()]

    @property
    def optional(self) -> bool:
        """Optional skills are installed only when asked for (--with / --skills)."""
        return self.metadata.get("install") == "optional"


def load_skills(source: Path, catalog: Catalog) -> list[Skill]:
    if not source.is_dir():
        raise SkillpackError(f"skills source {source} is not a directory")
    skills = []
    for skill_md in sorted(source.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8")
        try:
            raw, body = fm.split(text)
            fields, problems = fm.parse(raw), []
        except fm.FrontmatterError as exc:
            fields, body, problems = {}, text, [f"frontmatter: {exc}"]
        skills.append(Skill(skill_md.parent.name, skill_md.parent, fields, body, catalog, problems))
    return skills


def catalog_for(source: Path, explicit: str | None = None) -> Catalog:
    return Catalog.load(Path(explicit) if explicit else source.parent / "catalog.json")
