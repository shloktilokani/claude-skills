"""File trees, line-ending normalisation, overlay blocks, and hashing.

A skill tree is ``{relative/posix/path: bytes}``. Hashes are computed over the *master part*:
  * text files with CRLF normalised to LF (a Windows checkout never looks "tailored");
  * the project-tailoring block removed from SKILL.md (tailoring survives updates);
  * the ``project/`` sub-folder and OS/editor junk ignored.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
from pathlib import Path

from . import SkillpackError

TAILOR_BEGIN = "<!-- project-tailoring:begin -->"
TAILOR_END = "<!-- project-tailoring:end -->"
NOTES_BEGIN = "<!-- library-notes:begin -->"
NOTES_END = "<!-- library-notes:end -->"
PROJECT_SUBDIR = "project"

JUNK_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "__pycache__", ".pytest_cache", ".git"}
JUNK_SUFFIXES = (".pyc", ".pyo", ".swp", ".swo", "~", ".tmp", ".bak", ".orig")


def is_junk(rel: str) -> bool:
    parts = rel.split("/")
    if any(p in JUNK_NAMES for p in parts):
        return True
    name = parts[-1]
    return name.startswith(".skillpack-") or name.startswith("~$") or name.endswith(JUNK_SUFFIXES)


def is_text(data: bytes) -> bool:
    if b"\0" in data[:8192]:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def normalize(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n") if is_text(data) else data


def read_tree(folder: Path) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    if not folder.is_dir():
        return out
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder).as_posix()
        if p.is_file() and not is_junk(rel):
            out[rel] = p.read_bytes()
    return out


# --------------------------------------------------------------------------- marked blocks
def has_marker(text: str, marker: str) -> bool:
    """True when ``marker`` stands alone on a line (prose that merely mentions it does not count)."""
    return re.search(rf"(?m)^[ \t]*{re.escape(marker)}[ \t]*\r?$", text) is not None


def _find_block(text: str, begin: str, end: str, label: str) -> tuple[int, int] | None:
    # Markers count only alone on their own line, so docs can mention them inline or in code samples.
    starts = [m.start() for m in re.finditer(rf"(?m)^[ \t]*{re.escape(begin)}[ \t]*$", text)]
    ends = [m.start() for m in re.finditer(rf"(?m)^[ \t]*{re.escape(end)}[ \t]*$", text)]
    if not starts and not ends:
        return None
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        raise SkillpackError(f"malformed {label} block: expected exactly one '{begin}' followed by one '{end}'")
    # ends[0] is the start of the end marker's line (indent included); step to the marker's own end.
    return starts[0], text.index(end, ends[0]) + len(end)


def split_tailoring(text: str) -> tuple[str, str]:
    """Return (text without the tailoring block, the block including markers or '')."""
    text = text.replace("\r\n", "\n")
    span = _find_block(text, TAILOR_BEGIN, TAILOR_END, "project-tailoring")
    if span is None:
        return text, ""
    s, e = span
    master = (text[:s].rstrip("\n") + "\n" + text[e:].lstrip("\n")).rstrip("\n") + "\n"
    return master, text[s:e]


def join_tailoring(master: str, block: str) -> str:
    if not block:
        return master
    return master.rstrip("\n") + "\n\n" + block.strip("\n") + "\n"


def strip_library_notes(text: str) -> str:
    """Return SKILL.md text with the library-notes block removed (the upstream part of a vendored skill)."""
    text = text.replace("\r\n", "\n")
    span = _find_block(text, NOTES_BEGIN, NOTES_END, "library-notes")
    if span is None:
        return text
    s, e = span
    return (text[:s].rstrip("\n") + "\n" + text[e:].lstrip("\n")).rstrip("\n") + "\n"


def master_part(files: dict[str, bytes]) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for rel, data in files.items():
        if is_junk(rel) or rel == PROJECT_SUBDIR or rel.startswith(PROJECT_SUBDIR + "/"):
            continue
        data = normalize(data)
        if rel == "SKILL.md":
            data = split_tailoring(data.decode("utf-8"))[0].encode("utf-8")
        out[rel] = data
    return out


def tree_hash(files: dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for rel, data in sorted(master_part(files).items()):
        h.update(rel.encode("utf-8") + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def text_hash(data: bytes) -> str:
    return hashlib.sha256(normalize(data)).hexdigest()


# --------------------------------------------------------------------------- safe writes
def _make_writable(path: Path) -> None:
    try:
        os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)
    except OSError:
        pass


def inside(base: Path, path: Path) -> bool:
    """True when ``path`` resolves (following symlinks and junctions) to a location under ``base``."""
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except (ValueError, OSError):
        return False


def write_bytes(path: Path, data: bytes) -> None:
    if path.is_symlink():
        raise SkillpackError(f"refusing to write through a symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.write_bytes(data)
    except PermissionError:
        _make_writable(path)
        try:
            path.write_bytes(data)
        except PermissionError as exc:
            raise SkillpackError(f"cannot write {path}: {exc.strerror} (is it open in another program?)") from None


def remove_file(path: Path) -> None:
    try:
        path.unlink()
    except PermissionError:
        _make_writable(path)
        try:
            path.unlink()
        except PermissionError as exc:
            raise SkillpackError(f"cannot remove {path}: {exc.strerror}") from None


def replace_tree(dest: Path, files: dict[str, bytes], base: Path | None = None) -> None:
    """Write ``files`` into ``dest``. Files the master does not ship (a project's own additions, the
    ``project/`` folder) are never deleted. Refuses to write if ``dest`` leaves ``base`` through a
    symlink or junction."""
    if base is not None and (dest.is_symlink() or not inside(base, dest)):
        raise SkillpackError(f"refusing to write {dest}: it is a symlink or resolves outside {base}")
    for rel, data in files.items():
        target = dest / rel
        if base is not None and not inside(base, target.parent if target.parent.exists() else dest):
            raise SkillpackError(f"refusing to write {target}: it resolves outside {base}")
        if target.exists() and not target.is_symlink() and target.read_bytes() == data:
            continue
        write_bytes(target, data)
