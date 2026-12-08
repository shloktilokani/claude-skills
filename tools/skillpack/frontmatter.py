"""A deliberately small YAML-subset parser for SKILL.md frontmatter.

Supported (everything this library and the Agent Skills spec use):
  key: plain scalar            (indented continuation lines are folded with a space)
  key: "double quoted"         (JSON escapes)
  key: 'single quoted'         ('' is a literal quote)
  key: [a, "b, c", d]          (flow list of scalars)
  key: > / >- / | / |-         (block scalars)
  key:                         (one-level map of scalars, indented two or more spaces)
    sub: value
  # comment lines

Anything else (flow maps, anchors, aliases, tags, nested maps, tabs) raises FrontmatterError
instead of being silently misparsed.
"""
from __future__ import annotations

import json
import re

KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$")


class FrontmatterError(ValueError):
    pass


def split(text: str) -> tuple[str, str]:
    """Return (raw frontmatter without the --- fences, body). Raises if absent or unterminated."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    if not text.startswith("---\n"):
        raise FrontmatterError("missing frontmatter (file must start with ---)")
    end = text.find("\n---", 3)
    while end != -1 and text[end + 4:end + 5] not in ("\n", ""):
        end = text.find("\n---", end + 4)
    if end == -1:
        raise FrontmatterError("unterminated frontmatter")
    return text[4:end + 1], text[end + 5:]


def _scalar(value: str, where: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if value[0] == '"':
        try:
            out = json.loads(value)
        except json.JSONDecodeError as exc:
            raise FrontmatterError(f"{where}: bad double-quoted string ({exc.msg})") from None
        if not isinstance(out, str):
            raise FrontmatterError(f"{where}: expected a string")
        return out
    if value[0] == "'":
        if len(value) < 2 or value[-1] != "'":
            raise FrontmatterError(f"{where}: unterminated single-quoted string")
        return value[1:-1].replace("''", "'")
    if value[0] in "{&*!":
        raise FrontmatterError(f"{where}: unsupported YAML construct {value[0]!r}")
    if " #" in value:
        value = value[: value.index(" #")].rstrip()
    return value


def _flow_list(value: str, where: str) -> list[str]:
    inner = value.strip()[1:-1]
    items, buf, quote = [], "", ""
    for ch in inner:
        if quote:
            buf += ch
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
            buf += ch
        elif ch == ",":
            items.append(buf)
            buf = ""
        elif ch in "[]{}":
            raise FrontmatterError(f"{where}: nested collections are not supported")
        else:
            buf += ch
    if quote:
        raise FrontmatterError(f"{where}: unterminated quote in list")
    items.append(buf)
    return [_scalar(i, where) for i in items if i.strip()]


def parse(raw: str) -> dict[str, object]:
    """Parse raw frontmatter text into {key: str | list[str] | dict[str, str]}."""
    lines = raw.split("\n")
    out: dict[str, object] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if "\t" in line[: len(line) - len(line.lstrip())]:
            raise FrontmatterError(f"line {i + 1}: tab indentation is not allowed")
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line[0] == " ":
            raise FrontmatterError(f"line {i + 1}: unexpected indentation")
        m = KEY_RE.match(line)
        if not m:
            raise FrontmatterError(f"line {i + 1}: expected 'key: value', got {line.strip()[:40]!r}")
        key, value = m.group(1), (m.group(2) or "").rstrip()
        where = f"'{key}'"
        if key in out:
            raise FrontmatterError(f"{where}: duplicate key")
        i += 1
        # Gather indented continuation lines.
        block: list[str] = []
        while i < len(lines) and (lines[i].startswith(" ") or not lines[i].strip()):
            if not lines[i].strip() and (i + 1 >= len(lines) or not lines[i + 1].startswith(" ")):
                break
            block.append(lines[i])
            i += 1
        if value in (">", ">-", "|", "|-", ">+", "|+"):
            texts = [b.strip() for b in block]
            if value[0] == ">":
                paras, cur = [], []
                for t in texts:
                    if t:
                        cur.append(t)
                    else:
                        paras.append(" ".join(cur))
                        cur = []
                paras.append(" ".join(cur))
                out[key] = "\n".join(paras).strip()
            else:
                indent = min((len(b) - len(b.lstrip()) for b in block if b.strip()), default=0)
                out[key] = "\n".join(b[indent:] for b in block).rstrip("\n")
        elif value == "" and not block:
            out[key] = ""
        elif value == "":
            sub: dict[str, str] = {}
            indents = {len(b) - len(b.lstrip()) for b in block if b.strip() and not b.strip().startswith('#')}
            if len(indents) > 1:
                raise FrontmatterError(f"{where}: nested maps are not supported (use one indentation level)")
            for b in block:
                if not b.strip() or b.strip().startswith("#"):
                    continue
                sm = KEY_RE.match(b.strip())
                if not sm:
                    raise FrontmatterError(f"{where}: map entries must be 'key: value' ({b.strip()[:40]!r})")
                skey, sval = sm.group(1), (sm.group(2) or "")
                if sval.strip() in (">", "|", ">-", "|-"):
                    raise FrontmatterError(f"{where}.{skey}: block scalars inside maps are not supported")
                if sval.strip().startswith("["):
                    raise FrontmatterError(f"{where}.{skey}: metadata values must be strings, not lists")
                sub[skey] = _scalar(sval, f"{where}.{skey}")
            out[key] = sub
        elif value.startswith("["):
            if not value.endswith("]"):
                raise FrontmatterError(f"{where}: multi-line flow lists are not supported")
            if block:
                raise FrontmatterError(f"{where}: unexpected indented lines after a list")
            out[key] = _flow_list(value, where)
        else:
            if block and value[0] in "\"'":
                raise FrontmatterError(f"{where}: multi-line quoted strings are not supported")
            text = " ".join([value] + [b.strip() for b in block if b.strip()])
            out[key] = _scalar(text, where)
    return out


def quote(value: str) -> str:
    """Render a string as a YAML double-quoted scalar (JSON strings are valid YAML)."""
    return json.dumps(value, ensure_ascii=False)
