"""Shared fixtures: a small synthetic master library and an empty target project."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from skillpack.model import Catalog, load_skills  # noqa: E402

SECTIONS = ["Role Identity", "Responsibilities", "Technical Skill Set", "Decision-Making Lens", "Trigger Signals",
            "Collaboration Behavior", "Output Style / Conventions", "Anti-Patterns", "Stack Detection & Adaptation"]


def skill_md(name: str, tier: str = "practice", extra_meta: str = "", body_extra: str = "") -> str:
    body = "\n\n".join(f"## {s}\n\n- {name} {s.lower()} text." for s in SECTIONS)
    return (f"---\nname: {name}\ndescription: \"Does {name} things. Use when {name} applies.\"\nmetadata:\n"
            f"  title: \"{name.title()}\"\n  category: \"Engineering\"\n  tier: {tier}\n"
            f"  trigger_keywords: \"{name} keyword, shared keyword\"\n{extra_meta}---\n\n{body}\n{body_extra}")


ORCH = """---
description: "Routing map. Use first on any non-trivial task."
metadata:
  title: "Orchestrator"
  category: "Meta"
  tier: meta
---

# Orchestrator

## 1. Skill Index

<!-- generated:skill-index:begin -->
<!-- generated:skill-index:end -->

## 7. Project copies

Tailoring goes between `<!-- project-tailoring:begin -->` and `<!-- project-tailoring:end -->` lines.
"""


class Lib:
    def __init__(self, root: Path):
        self.root = root
        self.skills_dir = root / "skills"
        self.templates = root / "templates"

    @property
    def catalog(self) -> Catalog:
        return Catalog.load(self.root / "catalog.json")

    def skills(self):
        return load_skills(self.skills_dir, self.catalog)

    def write(self, rel: str, text: str) -> None:
        p = self.skills_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))


@pytest.fixture
def lib(tmp_path: Path) -> Lib:
    root = tmp_path / "master"
    real = json.loads((REPO / "catalog.json").read_text(encoding="utf-8"))
    real["always_include"] = ["_orchestrator", "core"]
    real["third_party"] = {}
    (root / "skills").mkdir(parents=True)
    (root / "catalog.json").write_text(json.dumps(real), encoding="utf-8")
    lib = Lib(root)
    lib.write("_orchestrator/SKILL.md", ORCH)
    lib.write("core/SKILL.md", skill_md("core", "constitution"))
    lib.write("alpha/SKILL.md", skill_md("alpha"))
    lib.write("beta/SKILL.md", skill_md("beta", "persona"))
    lib.write("beta/references/notes.md", "# Beta notes\n\nSee `.claude/skills/beta/SKILL.md`.\n")
    lib.write("extra/SKILL.md", skill_md("extra", "supporting", extra_meta='  install: "optional"\n'))
    (root / "templates" / "project").mkdir(parents=True)
    (root / "templates" / "project" / "README.md").write_text(
        "# Installed\n\nFrom {{commit}}; routing at `{{orchestrator}}/SKILL.md` in `{{skills_dir}}`.\n", encoding="utf-8")
    (root / "templates" / "claude" / "hooks").mkdir(parents=True)
    (root / "templates" / "claude" / "hooks" / "h.py").write_text("print('hook')\n", encoding="utf-8")
    return lib


@pytest.fixture
def project(tmp_path: Path) -> Path:
    p = tmp_path / "project"
    p.mkdir()
    return p
