"""Install into, check, and adopt target projects.

Per skills folder (``.claude/skills`` and/or ``.agents/skills``) a manifest records what skillpack
installed, so later runs can tell an untouched skill (safe to update) from one edited in the
project (kept as-is), and remember skills the project removed (never re-added uninvited).
"""
from __future__ import annotations

import datetime as _dt
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import SkillpackError
from .agents import AGENTS, resolve_layout
from .generate import (ORCHESTRATOR, agents_md_block, claude_md_block, import_block, render_skill,
                       upsert_block)
from .model import CLAUDE_DIR, STANDARD_DIR, Catalog, Skill
from .trees import (TAILOR_BEGIN, TAILOR_END, has_marker, inside, join_tailoring, normalize, read_tree, replace_tree,
                    split_tailoring, text_hash, tree_hash, write_bytes)

MANIFEST_NAME = ".skillpack-manifest.json"
SCHEMA = 2
LEGACY_ACK_FILE = ".project_only_ok.txt"
TEMPLATES_DEST = "_templates"
# Docs that skillpack v1 copied into .claude/skills/; they describe the master, not the project.
LEGACY_MASTER_DOCS = ("NEW_PROJECT_SETUP.md", "EXISTING_PROJECT_SETUP.md", "MULTI_AGENT_SETUP.md")
LEGACY_SECTION_RE = re.compile(
    r"^(#{2,3}) +(?:project[ -]tailoring|project stack notes|project rules|project[- ]specific|project notes)\b.*$|"
    r"^(#{2,3}) +.*\b(?:this copy only|removals for this project)\b.*$", re.I | re.M)


# --------------------------------------------------------------------------- manifest
@dataclass
class Manifest:
    path: Path
    layout: str
    skills: dict[str, str] = field(default_factory=dict)   # name -> master-part hash last installed ("" = unknown)
    excluded: list[str] = field(default_factory=list)       # never (re)install unless explicitly requested
    project_only: list[str] = field(default_factory=list)   # acknowledged project-specific skills
    files: dict[str, str] = field(default_factory=dict)     # support files -> hash as installed
    only: list[str] = field(default_factory=list)           # remembered --skills selection ("" list = everything)
    agents: list[str] = field(default_factory=list)
    instructions: bool = True
    source_commit: str = ""
    installed_at: str = ""
    schema: int = 0                                         # 0 = no manifest on disk

    @classmethod
    def load(cls, root: Path, layout: str) -> "Manifest":
        path = root / MANIFEST_NAME
        m = cls(path, layout)
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise SkillpackError(f"{path} is corrupt ({exc}). Fix or delete it, then run `skillpack adopt`.") from None
            if not isinstance(data, dict):
                raise SkillpackError(f"{path} is not a skillpack manifest (expected a JSON object). Fix or delete it.")
            m.schema = int(data.get("schema", 1))
            if m.schema > SCHEMA:
                raise SkillpackError(f"{path} was written by a newer skillpack (schema {m.schema}); update this tool.")
            raw = data.get("skills", {})
            m.skills = {k: (v if isinstance(v, str) else str(v.get("hash", ""))) for k, v in raw.items()}
            m.excluded = list(data.get("excluded", []))
            m.project_only = list(data.get("project_only", []))
            m.files = dict(data.get("files", {}))
            m.only = list(data.get("only", []))
            m.agents = list(data.get("agents", []))
            m.instructions = bool(data.get("instructions", True))
            m.source_commit = data.get("source_commit", "")
            m.installed_at = data.get("installed_at", "")
        ack = root / LEGACY_ACK_FILE
        if ack.exists():
            for line in ack.read_text(encoding="utf-8").splitlines():
                if line.strip() and not line.startswith("#") and line.strip() not in m.project_only:
                    m.project_only.append(line.strip())
        return m

    @property
    def exists(self) -> bool:
        return self.schema > 0

    def save(self, source_commit: str) -> None:
        data = {
            "tool": "skillpack", "schema": SCHEMA, "layout": self.layout, "source_commit": source_commit,
            "installed_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
            "agents": sorted(set(self.agents)), "instructions": self.instructions,
            "skills": dict(sorted(self.skills.items())), "excluded": sorted(set(self.excluded)),
            "project_only": sorted(set(self.project_only)), "files": dict(sorted(self.files.items())),
            "only": sorted(set(self.only)),
        }
        write_bytes(self.path, (json.dumps(data, indent=2) + "\n").encode("utf-8"))


# --------------------------------------------------------------------------- helpers
def git_commit(repo: Path) -> str:
    def run(*args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout
    try:
        commit = run("rev-parse", "--short", "HEAD").strip()
        dirty = run("status", "--porcelain", "--", "skills", "templates").strip()
        return commit + ("+dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def layout_of(rel_dir: str) -> str:
    return "claude" if rel_dir == CLAUDE_DIR else "standard"


def layout_name(skill: Skill, layout: str) -> str:
    return skill.folder if layout == "claude" else skill.export_name


def _names(value: str | None) -> list[str]:
    return [x.strip() for x in value.split(",") if x.strip()] if value else []


def select(skills: list[Skill], catalog: Catalog, only: str | None, exclude: str | None,
           with_: str | None) -> tuple[list[Skill], set[str], set[str]]:
    """Return (skills to consider, explicitly requested names, explicitly excluded names)."""
    by_name = {s.folder: s for s in skills} | {s.export_name: s for s in skills}
    only_l, excl_l, with_l = _names(only), _names(exclude), _names(with_)
    unknown = [n for n in only_l + excl_l + with_l if n not in by_name]
    if unknown:
        raise SkillpackError(f"unknown skill name(s): {', '.join(unknown)} (see `skillpack list`)")
    always = set(catalog.always_include)
    blocked = [n for n in excl_l if by_name[n].folder in always]
    if blocked:
        raise SkillpackError(f"cannot exclude always-included skill(s): {', '.join(blocked)}")
    explicit = {by_name[n].folder for n in only_l + with_l}
    excluded = {by_name[n].folder for n in excl_l}
    chosen = []
    for s in skills:
        if s.folder in always or s.folder in explicit:
            chosen.append(s)
        elif only_l or s.optional or s.folder in excluded:
            continue
        else:
            chosen.append(s)
    return chosen, explicit, excluded


def support_files(templates: Path, layout: str, commit: str, catalog: Catalog) -> dict[str, bytes]:
    """Files that travel with the skills: a project README and (Claude layout) the templates."""
    out: dict[str, bytes] = {}
    readme = templates / "project" / "README.md"
    if readme.exists():
        text = normalize(readme.read_bytes()).decode("utf-8")
        orch = ORCHESTRATOR if layout == "claude" else catalog.name_map.get(ORCHESTRATOR, ORCHESTRATOR)
        text = text.replace("{{commit}}", commit.replace("+dirty", "")).replace("{{orchestrator}}", orch) \
                   .replace("{{skills_dir}}", CLAUDE_DIR if layout == "claude" else STANDARD_DIR)
        out["README.md"] = text.encode("utf-8")
    if layout == "claude" and templates.is_dir():
        for rel, data in read_tree(templates).items():
            if not rel.startswith("project/"):
                out[f"{TEMPLATES_DEST}/{rel}"] = normalize(data)
    return out


@dataclass
class Result:
    lines: list[str] = field(default_factory=list)

    def add(self, text: str) -> None:
        self.lines.append(text)


# --------------------------------------------------------------------------- install
def install(source: Path, templates: Path, catalog: Catalog, skills: list[Skill], target: Path, agent_keys: list[str],
            *, only: str | None = None, exclude: str | None = None, with_: str | None = None, force: bool = False,
            dry: bool = False, instructions: bool | None = None, dogfood: bool = False) -> Result:
    res = Result()
    target = target.resolve()
    if not target.is_dir():
        raise SkillpackError(f"target {target} is not a directory")
    if not dogfood and (target == source.parent.resolve() or target == source.resolve()):
        raise SkillpackError("target is the master library itself; use --dogfood to install into the master repo")
    dirs, warnings = resolve_layout(agent_keys)
    saved_only: list[str] = []
    saved_instructions: bool | None = None
    for rel_dir in dirs:
        prior = Manifest.load(target / rel_dir, layout_of(rel_dir))
        if prior.exists:
            saved_only = saved_only or prior.only
            saved_instructions = prior.instructions if saved_instructions is None else saved_instructions
    if only is not None and only.strip().lower() == "all":
        effective_only = None            # explicit "everything": forget the remembered selection
    elif only is not None:
        effective_only = only
    else:
        effective_only = ",".join(saved_only) or None   # update/install keep an earlier --skills selection
    chosen, explicit, excluded_now = select(skills, catalog, effective_only, exclude, with_)
    final_instructions = instructions if instructions is not None else (True if saved_instructions is None else saved_instructions)
    non_claude = [k for k in agent_keys if k != "claude"]
    if final_instructions:  # a malformed marker must stop the run before any skill is written
        for name in (["AGENTS.md"] if non_claude else []) + (["GEMINI.md"] if "gemini" in agent_keys else []) + \
                    (["CLAUDE.md"] if "claude" in agent_keys else []):
            upsert_block(target / name, "x\n", True)
    commit = git_commit(source.parent)
    tag = "[dry-run] " if dry else ""
    res.add(f"{tag}skillpack install: {len(chosen)} skills for {', '.join(AGENTS[k].label for k in agent_keys)} "
            f"(master {commit})")
    master_by_layout: dict[str, dict[str, Skill]] = {}
    for rel_dir in dirs:
        layout = layout_of(rel_dir)
        root = target / rel_dir
        m = Manifest.load(root, layout)
        m.only = _names(effective_only)
        master = {layout_name(s, layout): s for s in skills}
        master_by_layout[layout] = master
        explicit_l = {layout_name(master_s, layout) for master_s in skills if master_s.folder in explicit}
        for s in skills:
            if s.folder in excluded_now:
                name = layout_name(s, layout)
                if name not in m.excluded:
                    m.excluded.append(name)
        m.excluded = [n for n in m.excluded if n not in explicit_l]
        buckets: dict[str, list[str]] = {k: [] for k in (
            "added", "updated", "unchanged", "kept (edited outside the tailoring block; merge by hand or --force)",
            "kept (not managed by skillpack; run `skillpack adopt`)", "excluded",
            "removed in project (now recorded as excluded)")}
        pending: list[tuple[Skill, str]] = []
        for s in chosen:
            name = layout_name(s, layout)
            if name in m.excluded:
                buckets["excluded"].append(name)
                continue
            dest = root / name
            if not dest.exists() and name in m.skills and name not in explicit_l:
                m.skills.pop(name)
                m.excluded.append(name)
                buckets["removed in project (now recorded as excluded)"].append(name)
                continue
            pending.append((s, name))
        # The orchestrator indexes exactly the skills that will be present, so it is rendered last.
        pending.sort(key=lambda p: p[0].folder == ORCHESTRATOR)
        for s, name in pending:
            dest = root / name
            installed = None
            if s.folder == ORCHESTRATOR:
                present = set(m.skills) | {n for _, n in pending}
                installed = [master[n] for n in sorted(present) if n in master]
            fresh_files = render_skill(s, layout, installed)
            fresh = tree_hash(fresh_files)
            recorded = m.skills.get(name)
            if dest.exists():
                current_files = read_tree(dest)
                current = tree_hash(current_files)
                if current == fresh:
                    buckets["unchanged"].append(name)
                    m.skills[name] = fresh
                    continue
                if recorded is None and not force:
                    buckets["kept (not managed by skillpack; run `skillpack adopt`)"].append(name)
                    continue
                if recorded is not None and current != recorded and not force:
                    buckets["kept (edited outside the tailoring block; merge by hand or --force)"].append(name)
                    continue
                overlay = split_tailoring(current_files.get("SKILL.md", b"").decode("utf-8", errors="replace"))[1]
                action = "updated"
            else:
                overlay, action = "", "added"
            out = dict(fresh_files)
            out["SKILL.md"] = join_tailoring(fresh_files["SKILL.md"].decode("utf-8"), overlay).encode("utf-8")
            if not dry:
                replace_tree(dest, out, base=root)
            buckets[action].append(name)
            m.skills[name] = fresh
        # Support files.
        fbuckets: dict[str, list[str]] = {"written": [], "unchanged": [], "kept (modified in project)": []}
        for rel, data in support_files(templates, layout, commit, catalog).items():
            dest = root / rel
            fresh = text_hash(data)
            if dest.exists():
                current = text_hash(dest.read_bytes())
                if current == fresh:
                    fbuckets["unchanged"].append(rel)
                    m.files[rel] = fresh
                    continue
                if m.files.get(rel) != current and not force:
                    fbuckets["kept (modified in project)"].append(rel)
                    continue
            if not dry:
                if not inside(root, dest.parent if dest.parent.exists() else root):
                    raise SkillpackError(f"refusing to write {dest}: it resolves outside {root}")
                write_bytes(dest, data)
            fbuckets["written"].append(rel)
            m.files[rel] = fresh
        m.agents = sorted(set(m.agents) | set(agent_keys))
        if instructions is not None:
            m.instructions = instructions
        elif not m.exists:
            m.instructions = True
        if not dry:
            m.save(commit)
        res.add(f"  {rel_dir}/: " + ", ".join(f"{len(v)} {k.split(' (')[0]}" for k, v in buckets.items() if v))
        for k, v in buckets.items():
            if v and k not in ("unchanged", "added", "updated"):
                res.add(f"      {k}: {', '.join(sorted(v))}")
            elif v and k in ("added", "updated") and len(v) <= 12:
                res.add(f"      {k}: {', '.join(sorted(v))}")
        res.add(f"  {rel_dir}/ support files: {len(fbuckets['written'])} written, {len(fbuckets['unchanged'])} unchanged"
                + (f", kept: {', '.join(fbuckets['kept (modified in project)'])}" if fbuckets["kept (modified in project)"] else ""))
        legacy = [d for d in LEGACY_MASTER_DOCS if (root / d).exists()]
        if legacy:
            res.add(f"      note: {', '.join(legacy)} are master-library docs copied by an older installer; safe to delete.")
    # Instruction files (validated up front, so a failure here cannot leave a half-installed project).
    if non_claude and final_instructions:
        skills_dir = STANDARD_DIR if STANDARD_DIR in dirs else CLAUDE_DIR
        layout = layout_of(skills_dir)
        man = Manifest.load(target / skills_dir, layout) if not dry else None
        names = set(man.skills) if man else {layout_name(s, layout) for s in chosen}
        listed = [s for s in skills if layout_name(s, layout) in names]
        res.add("  " + upsert_block(target / "AGENTS.md", agents_md_block(listed, skills_dir, catalog), dry, "# AGENTS.md"))
        if "gemini" in agent_keys:
            res.add("  " + upsert_block(target / "GEMINI.md", import_block("@./AGENTS.md"), dry, "# GEMINI.md"))
    if not final_instructions:
        res.add("  instruction files (CLAUDE.md/AGENTS.md/GEMINI.md): not touched (disabled for this project)")
    elif "claude" in agent_keys:
        res.add("  " + upsert_block(target / "CLAUDE.md", claude_md_block(), dry, "# CLAUDE.md"))
    for w in warnings:
        res.add(f"  note: {w}")
    if dry:
        res.add("Dry run: nothing was written.")
    return res


# --------------------------------------------------------------------------- check
def check(source: Path, templates: Path, catalog: Catalog, skills: list[Skill], target: Path) -> dict:
    """Read-only status report for every skills folder in the target that has a manifest."""
    target = target.resolve()
    commit = git_commit(source.parent)
    report: dict = {"target": str(target), "master_commit": commit, "roots": []}
    for rel_dir in (CLAUDE_DIR, STANDARD_DIR):
        root = target / rel_dir
        if not root.is_dir():
            continue
        layout = layout_of(rel_dir)
        m = Manifest.load(root, layout)
        master = {layout_name(s, layout): s for s in skills}
        present = sorted(p.name for p in root.iterdir() if p.is_dir() and (p / "SKILL.md").exists())
        st: dict[str, list[str]] = {k: [] for k in (
            "up to date", "update available", "tailored (edited outside the tailoring block)",
            "tailored + master changed", "unmanaged (run adopt)", "removed in project", "excluded",
            "removed from master", "project-only", "project-only (acknowledged)", "new in master",
            "with tailoring block")}
        installed = [master[n] for n in sorted(m.skills) if n in master]
        for name in present:
            dest = root / name
            src = master.get(name)
            if src is None:
                st["project-only (acknowledged)" if name in m.project_only else "project-only"].append(name)
                continue
            files = read_tree(dest)
            if has_marker(files.get("SKILL.md", b"").decode("utf-8", errors="replace"), TAILOR_BEGIN):
                st["with tailoring block"].append(name)
            if name not in m.skills:
                st["unmanaged (run adopt)"].append(name)
                continue
            current = tree_hash(files)
            fresh = tree_hash(render_skill(src, layout, installed if src.folder == ORCHESTRATOR else None))
            recorded = m.skills[name]
            tailored = current != recorded
            changed = fresh != recorded
            if current == fresh:
                st["up to date"].append(name)
            elif tailored and changed:
                st["tailored + master changed"].append(name)
            elif tailored:
                st["tailored (edited outside the tailoring block)"].append(name)
            else:
                st["update available"].append(name)
        for name in sorted(m.skills):
            if name not in present:
                (st["removed from master"] if name not in master else st["removed in project"]).append(name)
        st["excluded"] = sorted(n for n in m.excluded if n not in present)
        for name, s in sorted(master.items()):
            if name not in present and name not in m.skills and name not in m.excluded and not s.optional:
                st["new in master"].append(name)
        files_status: dict[str, list[str]] = {"modified in project": [], "update available": [], "missing": []}
        for rel, data in support_files(templates, layout, commit, catalog).items():
            dest = root / rel
            if not dest.exists():
                files_status["missing"].append(rel)
                continue
            cur, fresh, rec = text_hash(dest.read_bytes()), text_hash(data), m.files.get(rel)
            if cur == fresh:
                continue
            files_status["modified in project" if cur != rec else "update available"].append(rel)
        report["roots"].append({
            "dir": rel_dir, "manifest": m.exists, "manifest_schema": m.schema, "source_commit": m.source_commit,
            "status": {k: v for k, v in st.items() if v}, "files": {k: v for k, v in files_status.items() if v},
            "legacy_master_docs": [d for d in LEGACY_MASTER_DOCS if (root / d).exists()],
        })
    return report


ACTIONABLE = ("update available", "tailored + master changed", "unmanaged (run adopt)", "project-only",
              "new in master", "removed from master")


def format_check(report: dict, verbose: bool = False) -> list[str]:
    out = [f"Target: {report['target']}  (master {report['master_commit']})"]
    if not report["roots"]:
        out.append("No .claude/skills/ or .agents/skills/ folder found. Run `skillpack install` first.")
    for r in report["roots"]:
        head = f"{r['dir']}/"
        if not r["manifest"]:
            head += "  (no manifest: run `skillpack adopt` to start managing this copy)"
        elif r["manifest_schema"] < SCHEMA:
            head += f"  (manifest schema {r['manifest_schema']}: run `skillpack adopt` to upgrade it)"
        else:
            head += f"  (installed from master {r['source_commit']})"
        out.append(head)
        for k, v in r["status"].items():
            if k == "up to date" and not verbose:
                out.append(f"  {k}: {len(v)}")
            else:
                out.append(f"  {k} ({len(v)}): {', '.join(v)}")
        for k, v in r["files"].items():
            out.append(f"  support files {k}: {', '.join(v)}")
        if r["legacy_master_docs"]:
            out.append(f"  old master docs present (safe to delete): {', '.join(r['legacy_master_docs'])}")
    return out


# --------------------------------------------------------------------------- adopt
def move_legacy_sections(text: str) -> tuple[str, str]:
    """Move hand-written project sections (## Project Tailoring (X), ## Project Stack Notes (X), ...)
    into a project-tailoring block at the end. Returns (new text, moved text)."""
    text = text.replace("\r\n", "\n")
    if has_marker(text, TAILOR_BEGIN):
        return text, ""
    lines = text.split("\n")
    in_fence = False
    keep, moved, i = [], [], 0
    heading_re = re.compile(r"^(#{1,6}) ")
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else LEGACY_SECTION_RE.match(line)
        if m:
            level = len(m.group(1) or m.group(2))
            # Take a horizontal rule (and blank lines) sitting right before the section with it.
            while keep and keep[-1].strip() in ("", "---", "***", "___"):
                keep.pop()
            section = [line]
            i += 1
            fence = False
            while i < len(lines):
                if lines[i].startswith("```"):
                    fence = not fence
                hm = None if fence else heading_re.match(lines[i])
                if hm and len(hm.group(1)) <= level:
                    break
                section.append(lines[i])
                i += 1
            moved.append("\n".join(section).strip("\n"))
            continue
        keep.append(line)
        i += 1
    if not moved:
        return text, ""
    master = "\n".join(keep).rstrip("\n") + "\n"
    block = TAILOR_BEGIN + "\n" + "\n\n".join(moved) + "\n" + TAILOR_END
    return join_tailoring(master, block), "\n\n".join(moved)


def master_history(repo: Path) -> dict[str, set[str]]:
    """{skill folder: hashes of every version of it ever committed to the master (Claude layout)}."""
    hist: dict[str, set[str]] = {}
    try:
        commits = subprocess.run(["git", "-C", str(repo), "rev-list", "HEAD", "--", "skills", ".claude/skills"],
                                 capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return hist
    trees: dict[tuple[str, str], dict[str, str]] = {}
    for c in commits:
        out = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", c, "--", "skills", ".claude/skills"],
                             capture_output=True, text=True, check=True).stdout
        for line in out.splitlines():
            meta, path = line.split("\t", 1)
            _mode, kind, sha = meta.split()
            if kind != "blob":
                continue
            prefix = "skills/" if path.startswith("skills/") else ".claude/skills/"
            rest = path[len(prefix):]
            if "/" not in rest:
                continue
            folder, rel = rest.split("/", 1)
            trees.setdefault((c, folder), {})[rel] = sha
    blobs: dict[str, bytes] = {}
    needed = sorted({sha for t in trees.values() for sha in t.values()})
    if needed:
        proc = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input="\n".join(needed).encode() + b"\n",
                              capture_output=True, check=True)
        data, pos = proc.stdout, 0
        while pos < len(data):
            nl = data.index(b"\n", pos)
            sha, _kind, size = data[pos:nl].decode().split()
            start = nl + 1
            blobs[sha] = data[start:start + int(size)]
            pos = start + int(size) + 1
    for (c, folder), files in trees.items():
        if "SKILL.md" not in files:
            continue
        hist.setdefault(folder, set()).add(tree_hash({rel: blobs[sha] for rel, sha in files.items()}))
    return hist


def adopt(source: Path, templates: Path, catalog: Catalog, skills: list[Skill], target: Path, *,
          dry: bool = False) -> Result:
    """Start managing an existing project copy (manual copy, older installer, or hand-tailored)."""
    res = Result()
    target = target.resolve()
    tag = "[dry-run] " if dry else ""
    roots = [d for d in (CLAUDE_DIR, STANDARD_DIR) if (target / d).is_dir()]
    if not roots:
        raise SkillpackError(f"no {CLAUDE_DIR}/ or {STANDARD_DIR}/ folder under {target}; use `skillpack install`")
    commit = git_commit(source.parent)
    history = master_history(source.parent)
    for rel_dir in roots:
        layout = layout_of(rel_dir)
        root = target / rel_dir
        m = Manifest.load(root, layout)
        had_manifest = m.exists
        master = {layout_name(s, layout): s for s in skills}
        present = sorted(p.name for p in root.iterdir() if p.is_dir() and (p / "SKILL.md").exists())
        installed = [master[n] for n in present if n in master]
        b: dict[str, list[str]] = {k: [] for k in (
            "matches current master", "matches an older master version (install will update it)",
            "edited outside tailoring (merge by hand, then `install --force --skills NAME`)",
            "tailoring sections moved into a tailoring block", "project-only", "project-only (acknowledged)")}
        for name in present:
            src = master.get(name)
            if src is None:
                b["project-only (acknowledged)" if name in m.project_only else "project-only"].append(name)
                continue
            dest = root / name
            files = read_tree(dest)
            text = files["SKILL.md"].decode("utf-8", errors="replace")
            new_text, moved = move_legacy_sections(text)
            if moved:
                b["tailoring sections moved into a tailoring block"].append(name)
                out_text = new_text.replace("\n", "\r\n") if "\r\n" in text else new_text
                files["SKILL.md"] = out_text.encode("utf-8")
                if not dry:
                    write_bytes(dest / "SKILL.md", out_text.encode("utf-8"))
            current = tree_hash(files)
            fresh = tree_hash(render_skill(src, layout, installed if src.folder == ORCHESTRATOR else None))
            if current == fresh:
                b["matches current master"].append(name)
                m.skills[name] = fresh
            elif layout == "claude" and current in history.get(src.folder, set()):
                b["matches an older master version (install will update it)"].append(name)
                m.skills[name] = current
            elif had_manifest and m.skills.get(name) == current:
                b["matches an older master version (install will update it)"].append(name)
            else:
                b["edited outside tailoring (merge by hand, then `install --force --skills NAME`)"].append(name)
                m.skills[name] = ""
        readme = root / "README.md"
        if readme.exists() and "This is the master copy" in readme.read_text(encoding="utf-8", errors="replace"):
            # A README copied from the master by an older installer or by hand: let install replace it.
            m.files["README.md"] = text_hash(readme.read_bytes())
            res.add("  README.md: master-library README from an older copy; install will replace it with the project README")
        missing = sorted(n for n, s in master.items() if n not in present and n not in m.excluded and not s.optional)
        if not had_manifest:
            m.instructions = False  # an existing project already has its own CLAUDE.md/AGENTS.md guidance
            m.agents = ["claude"] if layout == "claude" else m.agents
        if not dry:
            m.save(commit)
        res.add(f"{tag}{rel_dir}/: " + ("upgraded manifest" if had_manifest else "created manifest") +
                f" (schema {SCHEMA})")
        for k, v in b.items():
            if v:
                res.add(f"  {k} ({len(v)}): {', '.join(v)}")
        if missing:
            res.add(f"  in master but not here ({len(missing)}): {', '.join(missing)}")
            res.add("    -> `skillpack install` adds them; `skillpack install --exclude a,b` declines them for good.")
        if b["project-only"]:
            res.add("    -> generalise reusable project-only skills into the master, or acknowledge them with "
                    "`skillpack acknowledge --target . --skills a,b`.")
        legacy = [d for d in LEGACY_MASTER_DOCS if (root / d).exists()]
        if legacy:
            res.add(f"  old master docs present (safe to delete): {', '.join(legacy)}")
    if dry:
        res.add("Dry run: nothing was written.")
    return res


def acknowledge(target: Path, names: list[str], dry: bool = False) -> Result:
    res = Result()
    for rel_dir in (CLAUDE_DIR, STANDARD_DIR):
        root = target.resolve() / rel_dir
        if not (root / MANIFEST_NAME).exists():
            continue
        m = Manifest.load(root, layout_of(rel_dir))
        added = [n for n in names if (root / n / "SKILL.md").exists() and n not in m.project_only]
        m.project_only += added
        if not dry:
            m.save(m.source_commit or "unknown")
        res.add(f"{rel_dir}/: acknowledged {', '.join(added) or 'nothing new'}")
    if not res.lines:
        raise SkillpackError("no skillpack manifest in the target; run `skillpack adopt` or `install` first")
    return res
