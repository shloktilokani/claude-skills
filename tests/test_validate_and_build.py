import subprocess
import sys

from skillpack.generate import build_targets
from skillpack.model import Catalog, load_skills
from skillpack.validate import validate

from conftest import REPO, skill_md


def errors(lib):
    reports, general = validate(lib.skills(), lib.catalog, lib.skills_dir)
    return {r.skill: r.errors for r in reports if r.errors}, [g for g in general if g.startswith("error")]


def test_fixture_library_is_valid(lib):
    assert errors(lib) == ({}, [])


def test_dangling_skill_reference_is_caught(lib):
    lib.write("alpha/SKILL.md", skill_md("alpha", body_extra="\nCo-load with `backend-engineer` here.\n"))
    errs, _ = errors(lib)
    assert any("backend-engineer" in e for e in errs["alpha"])


def test_tool_names_are_not_mistaken_for_skills(lib):
    lib.write("alpha/SKILL.md", skill_md("alpha", body_extra="\nRun `pip-audit` and `license-checker`.\n"))
    assert errors(lib) == ({}, [])


def test_missing_sections_metadata_and_bad_names(lib):
    lib.write("alpha/SKILL.md", skill_md("alpha").replace("## Anti-Patterns", "## Pitfalls"))
    lib.write("beta/SKILL.md", skill_md("beta").replace("  tier: practice\n", ""))
    lib.write("gamma/SKILL.md", skill_md("Gamma_X"))
    (lib.skills_dir / "stray").mkdir()
    errs, general = errors(lib)
    assert any("Anti-Patterns" in e for e in errs["alpha"])
    assert any("metadata.tier" in e for e in errs["beta"])
    assert any("not a valid" in e for e in errs["gamma"])
    assert any("stray" in g for g in general)


def test_master_must_not_carry_tailoring_block(lib):
    lib.write("alpha/SKILL.md", skill_md("alpha") + "\n<!-- project-tailoring:begin -->\nx\n<!-- project-tailoring:end -->\n")
    errs, _ = errors(lib)
    assert any("project-tailoring" in e for e in errs["alpha"])


def test_build_fills_generated_regions(lib):
    targets = build_targets(lib.root, lib.skills(), lib.catalog)
    orch = targets[lib.skills_dir / "_orchestrator/SKILL.md"]
    assert "| `alpha` |" in orch and "### Persona Roles" in orch


def test_real_library_validates_and_is_built():
    catalog = Catalog.load(REPO / "catalog.json")
    skills = load_skills(REPO / "skills", catalog)
    reports, general = validate(skills, catalog, REPO / "skills")
    assert {r.skill: r.errors for r in reports if r.errors} == {}
    assert [g for g in general if g.startswith("error")] == []
    for path, text in build_targets(REPO, skills, catalog).items():
        assert path.read_bytes().decode("utf-8").replace("\r\n", "\n") == text, f"{path} is stale: run build"


def test_cli_entry_point_runs():
    out = subprocess.run([sys.executable, str(REPO / "tools" / "skillpack"), "--version"], capture_output=True, text=True)
    assert out.returncode == 0 and "skillpack 2." in out.stdout
