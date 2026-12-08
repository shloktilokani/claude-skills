import json
from pathlib import Path

import pytest

from skillpack import SkillpackError
from skillpack.generate import BLOCK_BEGIN, BLOCK_END, upsert_block
from skillpack.project import MANIFEST_NAME, adopt, check, install
from skillpack.trees import TAILOR_BEGIN, TAILOR_END

from conftest import skill_md


def run_install(lib, project, agents=("claude",), **kw):
    return install(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), project, list(agents), **kw)


def run_check(lib, project):
    return check(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), project)


def status(report, root=".claude/skills"):
    return next(r for r in report["roots"] if r["dir"] == root)["status"]


def manifest(project, root=".claude/skills"):
    return json.loads((project / root / MANIFEST_NAME).read_text(encoding="utf-8"))


def snapshot(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_fresh_install_writes_skills_support_files_and_claude_block(lib, project):
    run_install(lib, project)
    root = project / ".claude/skills"
    assert sorted(p.name for p in root.iterdir() if p.is_dir()) == ["_orchestrator", "_templates", "alpha", "beta", "core"]
    assert not (root / "extra").exists(), "optional skills need --with"
    assert (root / "_templates/claude/hooks/h.py").exists()
    assert "routing at `_orchestrator/SKILL.md`" in (root / "README.md").read_text(encoding="utf-8")
    m = manifest(project)
    assert m["schema"] == 2 and set(m["skills"]) == {"_orchestrator", "alpha", "beta", "core"}
    assert BLOCK_BEGIN in (project / "CLAUDE.md").read_text(encoding="utf-8")
    orch = (root / "_orchestrator/SKILL.md").read_text(encoding="utf-8")
    assert "`alpha`" in orch and "`extra`" not in orch


def test_second_install_is_a_no_op(lib, project):
    run_install(lib, project)
    before = snapshot(project / ".claude/skills")
    res = run_install(lib, project)
    after = snapshot(project / ".claude/skills")
    assert {k: v for k, v in before.items() if MANIFEST_NAME not in k} == \
           {k: v for k, v in after.items() if MANIFEST_NAME not in k}
    assert "added" not in " ".join(res.lines) and "updated" not in " ".join(res.lines)
    assert set(status(run_check(lib, project))) == {"up to date"}


def test_update_replaces_master_part_and_keeps_tailoring(lib, project):
    run_install(lib, project)
    skill = project / ".claude/skills/alpha/SKILL.md"
    block = f"{TAILOR_BEGIN}\n## Project tailoring\n- our port is <PORT>\n{TAILOR_END}\n"
    skill.write_text(skill.read_text(encoding="utf-8") + "\n" + block, encoding="utf-8")
    (project / ".claude/skills/alpha/project").mkdir()
    (project / ".claude/skills/alpha/project/local.md").write_text("local", encoding="utf-8")
    assert "up to date" in status(run_check(lib, project))  # tailoring block is not drift
    lib.write("alpha/SKILL.md", skill_md("alpha", body_extra="\n- new master rule\n"))
    assert status(run_check(lib, project))["update available"] == ["alpha"]
    run_install(lib, project)
    text = skill.read_text(encoding="utf-8")
    assert "new master rule" in text and "our port is <PORT>" in text
    assert text.rstrip().endswith(TAILOR_END)
    assert (project / ".claude/skills/alpha/project/local.md").exists()
    assert "alpha" in status(run_check(lib, project))["up to date"]


def test_edit_outside_block_is_kept_until_forced(lib, project):
    run_install(lib, project)
    skill = project / ".claude/skills/beta/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8").replace("beta role identity text", "LOCAL EDIT"), encoding="utf-8")
    lib.write("beta/SKILL.md", skill_md("beta", "persona", body_extra="\n- master change\n"))
    assert status(run_check(lib, project))["tailored + master changed"] == ["beta"]
    res = run_install(lib, project)
    assert "LOCAL EDIT" in skill.read_text(encoding="utf-8")
    assert any("edited outside the tailoring block" in line and "beta" in line for line in res.lines)
    run_install(lib, project, force=True)
    assert "master change" in skill.read_text(encoding="utf-8")


def test_deleted_skill_is_remembered_and_not_reinstalled(lib, project):
    run_install(lib, project)
    import shutil
    shutil.rmtree(project / ".claude/skills/beta")
    run_install(lib, project)
    assert not (project / ".claude/skills/beta").exists()
    assert "beta" in manifest(project)["excluded"]
    run_install(lib, project, only="beta")
    assert (project / ".claude/skills/beta").exists()
    assert "beta" not in manifest(project)["excluded"]


def test_exclude_and_with_and_unknown_names(lib, project):
    run_install(lib, project, exclude="alpha", with_="extra")
    root = project / ".claude/skills"
    assert not (root / "alpha").exists() and (root / "extra").exists()
    assert "alpha" in manifest(project)["excluded"]
    with pytest.raises(SkillpackError):
        run_install(lib, project, only="nope")
    with pytest.raises(SkillpackError):
        run_install(lib, project, exclude="core")  # always-included


def test_subset_install_indexes_only_installed_skills(lib, project):
    run_install(lib, project, only="alpha")
    root = project / ".claude/skills"
    assert sorted(p.name for p in root.iterdir() if p.is_dir() and p.name != "_templates") == \
        ["_orchestrator", "alpha", "core"]
    orch = (root / "_orchestrator/SKILL.md").read_text(encoding="utf-8")
    assert "`alpha`" in orch and "`beta`" not in orch
    assert set(status(run_check(lib, project))) >= {"up to date", "new in master"}


def test_crlf_checkout_is_not_drift(lib, project):
    run_install(lib, project)
    for p in (project / ".claude/skills").rglob("*.md"):
        p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
    st = status(run_check(lib, project))
    assert set(st) == {"up to date"}


def test_target_is_master_is_refused(lib):
    with pytest.raises(SkillpackError):
        install(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), lib.root, ["claude"])


def test_corrupt_manifest_is_a_clear_error(lib, project):
    run_install(lib, project)
    (project / ".claude/skills" / MANIFEST_NAME).write_text("{not json", encoding="utf-8")
    with pytest.raises(SkillpackError, match="corrupt"):
        run_install(lib, project)


def test_standard_layout_renames_orchestrator_and_rewrites_paths(lib, project):
    run_install(lib, project, agents=("codex",))
    root = project / ".agents/skills"
    assert (root / "orchestrator/SKILL.md").exists() and not (root / "_orchestrator").exists()
    assert "name: orchestrator" in (root / "orchestrator/SKILL.md").read_text(encoding="utf-8")
    assert ".agents/skills/beta" in (root / "beta/references/notes.md").read_text(encoding="utf-8")
    agents_md = (project / "AGENTS.md").read_text(encoding="utf-8")
    assert "`.agents/skills/orchestrator/SKILL.md`" in agents_md and "`alpha`" in agents_md
    assert not (project / "CLAUDE.md").exists()


def test_claude_plus_codex_gives_claude_its_own_block(lib, project):
    run_install(lib, project, agents=("claude", "codex"))
    claude_md = (project / "CLAUDE.md").read_text(encoding="utf-8")
    assert "@AGENTS.md" not in claude_md and ".claude/skills/_orchestrator/SKILL.md" in claude_md
    assert manifest(project)["agents"] == ["claude", "codex"]
    assert manifest(project, ".agents/skills")["agents"] == ["claude", "codex"]


def test_agents_are_merged_across_runs(lib, project):
    run_install(lib, project, agents=("codex",))
    run_install(lib, project, agents=("gemini",))
    assert manifest(project, ".agents/skills")["agents"] == ["codex", "gemini"]


def test_upsert_block_preserves_crlf_and_outside_bytes(tmp_path):
    p = tmp_path / "AGENTS.md"
    p.write_bytes(b"# Ours\r\n\r\nKeep this.\r\n")
    upsert_block(p, f"{BLOCK_BEGIN}\nhello\n{BLOCK_END}\n", dry=False)
    data = p.read_bytes()
    assert data.startswith(b"# Ours\r\n\r\nKeep this.\r\n") and b"hello\r\n" in data and b"\n\n" not in data.replace(b"\r\n", b"")
    upsert_block(p, f"{BLOCK_BEGIN}\nbye\n{BLOCK_END}\n", dry=False)
    assert b"bye" in p.read_bytes() and b"hello" not in p.read_bytes()
    assert upsert_block(p, f"{BLOCK_BEGIN}\nbye\n{BLOCK_END}\n", dry=False).startswith("unchanged")
    p.write_bytes(b"x\n" + BLOCK_BEGIN.encode() + b"\nno end\n")
    with pytest.raises(SkillpackError):
        upsert_block(p, f"{BLOCK_BEGIN}\nz\n{BLOCK_END}\n", dry=False)


def test_no_instructions_is_remembered(lib, project):
    run_install(lib, project, instructions=False)
    assert not (project / "CLAUDE.md").exists()
    run_install(lib, project)
    assert not (project / "CLAUDE.md").exists()


def test_adopt_moves_legacy_tailoring_and_matches_master(lib, project):
    root = project / ".claude/skills"
    for name in ("alpha", "beta"):
        (root / name).mkdir(parents=True)
        (root / name / "SKILL.md").write_bytes((lib.skills_dir / name / "SKILL.md").read_bytes())
    (root / "beta/references").mkdir()
    (root / "beta/references/notes.md").write_bytes((lib.skills_dir / "beta/references/notes.md").read_bytes())
    alpha = root / "alpha/SKILL.md"
    alpha.write_text(alpha.read_text(encoding="utf-8") + "\n---\n\n## Project Tailoring (demo)\n\n- uses port <PORT>\n",
                     encoding="utf-8")
    (root / "local-only").mkdir()
    (root / "local-only/SKILL.md").write_text(skill_md("local-only"), encoding="utf-8")
    res = adopt(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), project)
    text = "\n".join(res.lines)
    assert "tailoring sections moved" in text and "project-only (1): local-only" in text
    moved = alpha.read_text(encoding="utf-8")
    assert TAILOR_BEGIN in moved and "## Project Tailoring (demo)" in moved.split(TAILOR_BEGIN)[1]
    m = manifest(project)
    assert m["instructions"] is False and set(m["skills"]) == {"alpha", "beta"}
    st = status(run_check(lib, project))
    assert st["up to date"] == ["alpha", "beta"] and st["project-only"] == ["local-only"]
    run_install(lib, project)
    assert not (project / "CLAUDE.md").exists(), "adopted projects keep their own instructions"
    assert "uses port <PORT>" in alpha.read_text(encoding="utf-8")


def test_adopt_marks_unknown_edits_for_manual_merge(lib, project):
    root = project / ".claude/skills/alpha"
    root.mkdir(parents=True)
    (root / "SKILL.md").write_text(skill_md("alpha").replace("alpha responsibilities text", "HAND EDIT"), encoding="utf-8")
    res = adopt(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), project)
    assert any("edited outside tailoring" in line for line in res.lines)
    run_install(lib, project)
    assert "HAND EDIT" in (root / "SKILL.md").read_text(encoding="utf-8")


def test_adopt_lets_install_replace_a_copied_master_readme(lib, project):
    root = project / ".claude/skills"
    (root / "alpha").mkdir(parents=True)
    (root / "alpha/SKILL.md").write_bytes((lib.skills_dir / "alpha/SKILL.md").read_bytes())
    (root / "README.md").write_text("# Library\n\n## This is the master copy\n", encoding="utf-8")
    adopt(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), project)
    run_install(lib, project)
    assert "Installed" in (root / "README.md").read_text(encoding="utf-8")
