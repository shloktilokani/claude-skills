import pytest

from skillpack import SkillpackError
from skillpack import frontmatter as fm
from skillpack.trees import (TAILOR_BEGIN, TAILOR_END, join_tailoring, split_tailoring, strip_library_notes,
                             tree_hash)


def test_parse_scalars_lists_maps_and_block_scalars():
    raw = ('name: x\ndescription: "Quoted: with \\"escapes\\""\nplain: a plain value # comment\n'
           "single: 'it''s'\nlist: [a, \"b, c\", d]\nfolded: >\n  one\n  two\n\n  para\n"
           "literal: |\n  line1\n    line2\nmetadata:\n  title: \"T\"\n  tier: practice\n")
    out = fm.parse(raw)
    assert out["description"] == 'Quoted: with "escapes"'
    assert out["plain"] == "a plain value"
    assert out["single"] == "it's"
    assert out["list"] == ["a", "b, c", "d"]
    assert out["folded"] == "one two\npara"
    assert out["literal"] == "line1\n  line2"
    assert out["metadata"] == {"title": "T", "tier": "practice"}


def test_plain_scalar_continuation_is_folded():
    assert fm.parse("description: first line\n  second line\n")["description"] == "first line second line"


@pytest.mark.parametrize("raw", [
    "key: {a: 1}\n",            # flow map
    "key: &anchor value\n",     # anchor
    "metadata:\n  sub:\n    deep: 1\n",
    "metadata:\n  tags: [a, b]\n",
    "\tkey: value\n",
    "key: [a, b\n",
    "dup: 1\ndup: 2\n",
    "not a key line\n",
])
def test_unsupported_yaml_is_rejected(raw):
    with pytest.raises(fm.FrontmatterError):
        fm.parse(raw)


def test_split_requires_terminated_frontmatter():
    with pytest.raises(fm.FrontmatterError):
        fm.split("no frontmatter\n")
    with pytest.raises(fm.FrontmatterError):
        fm.split("---\nname: x\n")
    raw, body = fm.split("---\r\nname: x\r\n---\r\n\r\nbody\r\n")
    assert raw == "name: x\n" and body.strip() == "body"


def test_hash_ignores_line_endings_junk_tailoring_and_project_folder():
    base = {"SKILL.md": b"---\nname: a\n---\n\nbody\n", "references/r.md": b"ref\n"}
    crlf = {k: v.replace(b"\n", b"\r\n") for k, v in base.items()}
    tailored = dict(base)
    tailored["SKILL.md"] = join_tailoring(base["SKILL.md"].decode(), f"{TAILOR_BEGIN}\nlocal\n{TAILOR_END}").encode()
    extra = dict(base, **{"project/local.md": b"x", ".DS_Store": b"junk", "__pycache__/m.pyc": b"\0"})
    h = tree_hash(base)
    assert tree_hash(crlf) == h
    assert tree_hash(tailored) == h
    assert tree_hash(extra) == h
    assert tree_hash(dict(base, **{"references/r.md": b"changed\n"})) != h


def test_tailoring_block_round_trip_and_inline_mentions_ignored():
    master = f"# Skill\n\nMention `{TAILOR_BEGIN}` inline is prose, not a block.\n"
    block = f"{TAILOR_BEGIN}\n## Project tailoring\n- fact\n{TAILOR_END}"
    joined = join_tailoring(master, block)
    got_master, got_block = split_tailoring(joined)
    assert got_master == master and got_block == block
    assert split_tailoring(master) == (master, "")


def test_malformed_tailoring_block_raises():
    with pytest.raises(SkillpackError):
        split_tailoring(f"x\n{TAILOR_BEGIN}\nno end\n")
    with pytest.raises(SkillpackError):
        split_tailoring(f"{TAILOR_BEGIN}\na\n{TAILOR_END}\n{TAILOR_BEGIN}\nb\n{TAILOR_END}\n")


def test_strip_library_notes():
    text = "upstream\n\n<!-- library-notes:begin -->\nours\n<!-- library-notes:end -->\n"
    assert strip_library_notes(text) == "upstream\n"
