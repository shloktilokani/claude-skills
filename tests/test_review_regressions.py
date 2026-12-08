"""Regression tests for defects found in the independent review of restructure/v2."""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

from skillpack import SkillpackError
from skillpack import frontmatter as fm
from skillpack.generate import rewrite_text
from skillpack.project import MANIFEST_NAME, adopt, install
from skillpack.trees import TAILOR_BEGIN, TAILOR_END, split_tailoring

from conftest import REPO, skill_md


def run_install(lib, project, agents=("claude",), **kw):
    return install(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), project, list(agents), **kw)


def manifest(project, root=".claude/skills"):
    return json.loads((project / root / MANIFEST_NAME).read_text(encoding="utf-8"))


def test_force_never_deletes_files_the_project_added(lib, project):
    run_install(lib, project)
    skill_dir = project / ".claude/skills/alpha"
    (skill_dir / "mine.txt").write_text("keep", encoding="utf-8")
    (skill_dir / "notes").mkdir()
    (skill_dir / "notes/n.md").write_text("keep", encoding="utf-8")
    (skill_dir / "project").mkdir()
    (skill_dir / "project/a.md").write_text("keep", encoding="utf-8")
    lib.write("alpha/SKILL.md", skill_md("alpha", body_extra="\n- changed\n"))
    run_install(lib, project, force=True)
    assert "changed" in (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    assert all((skill_dir / f).exists() for f in ("mine.txt", "notes/n.md", "project/a.md"))


def test_install_refuses_to_write_through_a_link_out_of_the_target(lib, project, tmp_path):
    run_install(lib, project)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "precious.txt").write_text("precious", encoding="utf-8")
    link = project / ".claude/skills/alpha"
    import shutil
    shutil.rmtree(link)
    try:
        os.symlink(outside, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        if os.name != "nt":
            raise
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], capture_output=True)
        if made.returncode != 0:
            pytest.skip("cannot create a symlink or junction here")
    lib.write("alpha/SKILL.md", skill_md("alpha", body_extra="\n- changed\n"))
    with pytest.raises(SkillpackError, match="refusing"):
        run_install(lib, project, force=True, only="alpha")
    assert (outside / "precious.txt").read_text(encoding="utf-8") == "precious"
    assert not (outside / "SKILL.md").exists()


def test_subset_selection_is_remembered_by_update(lib, project):
    run_install(lib, project, only="alpha")
    assert manifest(project)["only"] == ["alpha"]
    from skillpack.cli import main
    main(["update", "--source", str(lib.skills_dir), "--target", str(project)])
    names = sorted(p.name for p in (project / ".claude/skills").iterdir() if p.is_dir() and p.name != "_templates")
    assert names == ["_orchestrator", "alpha", "core"]
    run_install(lib, project, only="all")
    assert (project / ".claude/skills/beta").exists() and manifest(project)["only"] == []


def test_no_instructions_stops_agents_md_and_gemini_md(lib, project):
    run_install(lib, project, agents=("claude", "codex", "gemini"), instructions=False)
    assert not any((project / f).exists() for f in ("AGENTS.md", "GEMINI.md", "CLAUDE.md"))
    run_install(lib, project, agents=("claude", "codex", "gemini"))
    assert not any((project / f).exists() for f in ("AGENTS.md", "GEMINI.md", "CLAUDE.md"))


def test_malformed_instruction_block_writes_nothing(lib, project):
    from skillpack.generate import BLOCK_BEGIN
    (project / "CLAUDE.md").write_text(f"mine\n{BLOCK_BEGIN}\nno end marker\n", encoding="utf-8")
    with pytest.raises(SkillpackError):
        run_install(lib, project)
    assert not (project / ".claude").exists()


def test_indented_tailoring_markers_are_recognised_and_survive_force(lib, project):
    run_install(lib, project)
    skill = project / ".claude/skills/alpha/SKILL.md"
    block = f"  {TAILOR_BEGIN}\nIND RULES\n  {TAILOR_END}\n"
    skill.write_text(skill.read_text(encoding="utf-8") + "\n" + block, encoding="utf-8")
    master, got = split_tailoring(skill.read_text(encoding="utf-8"))
    assert "IND RULES" in got and "IND RULES" not in master
    lib.write("alpha/SKILL.md", skill_md("alpha", body_extra="\n- changed\n"))
    run_install(lib, project, force=True)
    text = skill.read_text(encoding="utf-8")
    assert "IND RULES" in text and "changed" in text


def test_user_level_skills_path_is_not_rewritten_for_other_agents(lib):
    catalog = lib.catalog
    text = "Project `.claude/skills/x/` but personal `~/.claude/skills/x/`."
    assert rewrite_text(text, catalog) == "Project `.agents/skills/x/` but personal `~/.claude/skills/x/`."


def test_adopt_keeps_crlf_when_moving_legacy_sections(lib, project):
    root = project / ".claude/skills/alpha"
    root.mkdir(parents=True)
    text = skill_md("alpha") + "\n## Project Tailoring (demo)\n\n- fact\n"
    (root / "SKILL.md").write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    adopt(lib.skills_dir, lib.templates, lib.catalog, lib.skills(), project)
    data = (root / "SKILL.md").read_bytes()
    assert b"\r\n" in data and b"\n" not in data.replace(b"\r\n", b"")


def test_frontmatter_bom_and_bare_keys():
    raw, _ = fm.split("\ufeff---\nname: x\n---\n\nbody\n")
    assert raw == "name: x\n"
    assert fm.parse("name: x\ndescription:\n") == {"name": "x", "description": ""}


def test_newer_or_non_object_manifest_is_a_clear_error(lib, project):
    run_install(lib, project)
    path = project / ".claude/skills" / MANIFEST_NAME
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(dict(data, schema=99)), encoding="utf-8")
    with pytest.raises(SkillpackError, match="newer"):
        run_install(lib, project)
    path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(SkillpackError, match="not a skillpack manifest"):
        run_install(lib, project)


# ---- guard_paths hook: normalisation prevents fail-open
def _guard(path, project, deny="legacy/,vendor/"):
    env = dict(os.environ, GUARD_DENY_PATHS=deny, CLAUDE_PROJECT_DIR=project)
    r = subprocess.run([sys.executable, "-I", str(REPO / "templates/claude/hooks/guard_paths.py")],
                       input=json.dumps({"tool_input": {"file_path": path}}), capture_output=True, text=True, env=env)
    return '"deny"' in r.stdout


@pytest.mark.parametrize("path,project,denied", [
    (r"C:\proj\src\..\legacy\a.py", r"C:\proj", True),
    (r"C:\proj\Legacy\a.py", r"C:\proj", True),
    ("C:/proj/legacy/a.py", "/c/proj", True),
    ("/proj/src/../vendor/x.py", "/proj", True),
    ("legacy/a.py", "/proj", True),
    (r"C:\proj\legacy_notes.md", r"C:\proj", False),
    (r"C:\proj\docs\legacy\x.md", r"C:\proj", False),
])
def test_guard_paths_denies_through_dotdot_case_and_drive_forms(path, project, denied):
    assert _guard(path, project) is denied


# ---- shipped scripts
def _filter_script(tmp_path):
    src = (REPO / "skills/safe-database-access/scripts/query-readonly.sh").read_text(encoding="utf-8")
    import re
    src = re.sub(r"'<[A-Za-z_ -]*>'", "'x'", src)
    src = src[: src.index("command -v mysql")] + "echo PASSED-FILTER\n"
    p = tmp_path / "filter.sh"
    p.write_bytes(src.encode("utf-8"))  # LF kept as-is; write_text(newline=) needs Python 3.10+
    return p


@pytest.mark.skipif(subprocess.run(["bash", "--version"], capture_output=True).returncode != 0, reason="needs bash")
@pytest.mark.parametrize("sql,passes", [
    ("select 1", True), ("SELECT count(*) FROM t WHERE a = 'x'", True), ("show tables", True),
    (r"select 1 \! echo x", False), (r"SELECT 1 \T /tmp/log", False), (r"SELECT 1 \. /etc/passwd", False),
    ("delete from t", False), ("select 1; drop table t", False), ("select 1 into outfile '/tmp/x'", False),
    ("select load_file('/etc/passwd')", False), ("select 1 for update", False), ("select 1 -- c", False),
])
def test_read_wrapper_filter(tmp_path, sql, passes):
    out = subprocess.run(["bash", str(_filter_script(tmp_path)), sql], capture_output=True, text=True).stdout
    assert ("PASSED-FILTER" in out) is passes, out


@pytest.mark.skipif(subprocess.run(["bash", "--version"], capture_output=True).returncode != 0, reason="needs bash")
def test_csp_check_refuses_missing_dirs_and_sees_single_quotes(tmp_path):
    script = str(REPO / "skills/csp-strict-frontend/scripts/csp-check.sh")
    r = subprocess.run(["bash", script], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 2
    (tmp_path / "v").mkdir()
    (tmp_path / "js").mkdir()
    (tmp_path / "v/p.html").write_text("<a onclick='go()' style='x:y'>x</a>\n", encoding="utf-8")
    env = dict(os.environ, CSP_VIEW_DIR="v", CSP_VIEW_GLOB="*.html", CSP_JS_DIR="js")
    r = subprocess.run(["bash", script], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.returncode == 1 and r.stdout.count("[FAIL]") >= 2
