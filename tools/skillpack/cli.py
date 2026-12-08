"""Command line: python tools/skillpack <command> [options]

  list                     skills by tier (what an install would contain)
  agents                   which folders and instruction files each agent reads
  validate [--strict]      check every skill against the Agent Skills spec and library conventions
  build [--check]          regenerate the skill indexes/counts in the master (check: fail if stale)
  install --target DIR     install for one or more agents (default: claude)
  update  --target DIR     re-run install for the agents recorded in the project's manifest
  check   --target DIR     report what is stale, tailored, project-only, or new (read-only)
  adopt   --target DIR     start managing an existing copy (manual copy, old installer, hand-tailored)
  acknowledge --target DIR --skills a,b   mark project-only skills as deliberately project-specific
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import SkillpackError, __version__
from .agents import AGENTS, parse_agents
from .generate import build_targets
from .model import DEFAULT_SOURCE, catalog_for, load_skills
from .project import (ACTIONABLE, Manifest, acknowledge, adopt, check, format_check, install, layout_of)
from .validate import validate


def _ctx(args):
    source = Path(args.source).resolve()
    catalog = catalog_for(source, args.catalog)
    skills = load_skills(source, catalog)
    templates = Path(args.templates).resolve() if args.templates else source.parent / "templates"
    return source, catalog, skills, templates


def cmd_list(args) -> int:
    _source, catalog, skills, _t = _ctx(args)
    for tier in catalog.tiers:
        members = [s for s in skills if s.tier == tier.key]
        if members:
            print(f"{tier.label} ({len(members)}){'  [always installed]' if tier.install == 'always' else ''}")
            for s in sorted(members, key=lambda s: s.folder):
                flag = "  (optional: --with)" if s.optional else ""
                print(f"  {s.folder}{flag}")
    return 0


def cmd_agents(_args) -> int:
    print(f"{'agent':12} {'skills folders scanned (project)':58} instructions")
    for a in AGENTS.values():
        print(f"{a.key:12} {', '.join(a.skills_dirs):58} {a.instructions}")
        print(f"{'':12} {a.notes}")
    return 0


def cmd_validate(args) -> int:
    source, catalog, skills, _t = _ctx(args)
    reports, general = validate(skills, catalog, source, strict=args.strict)
    bad = 0
    warned = 0
    for r in reports:
        if r.errors:
            bad += 1
        if r.warnings:
            warned += 1
        if r.errors or (r.warnings and not args.quiet):
            print(f"{'x' if r.errors else '!'} {r.skill}")
            for e in r.errors:
                print(f"    error: {e}")
            for w in r.warnings:
                print(f"    warning: {w}")
        elif args.verbose:
            print(f"ok {r.skill}")
    for g in general:
        if g.startswith("info") and not args.verbose:
            continue
        print(g)
    gen_errors = sum(1 for g in general if g.startswith("error"))
    print(f"\n{len(reports) - bad}/{len(reports)} skills pass ({warned} with warnings) in {source}.")
    failed = bad or gen_errors or (args.strict and (warned or any(g.startswith("warning") for g in general)))
    return 1 if failed else 0


def cmd_build(args) -> int:
    source, catalog, skills, _t = _ctx(args)
    stale = []
    for path, text in build_targets(source.parent, skills, catalog).items():
        current = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
        if current != text:
            stale.append(path)
            if not args.check:
                path.write_bytes(text.encode("utf-8"))
    rel = [p.relative_to(source.parent).as_posix() for p in stale]
    if args.check:
        if stale:
            print("stale generated regions (run `python tools/skillpack build`): " + ", ".join(rel))
            return 1
        print("generated regions are up to date.")
        return 0
    print(("regenerated: " + ", ".join(rel)) if rel else "generated regions already up to date.")
    return 0


def _instructions_flag(args):
    if getattr(args, "no_instructions", False):
        return False
    if getattr(args, "instructions", False):
        return True
    return None


def cmd_install(args) -> int:
    source, catalog, skills, templates = _ctx(args)
    res = install(source, templates, catalog, skills, Path(args.target), parse_agents(args.agents),
                  only=args.skills, exclude=args.exclude, with_=args.with_, force=args.force, dry=args.dry_run,
                  instructions=_instructions_flag(args), dogfood=args.dogfood)
    print("\n".join(res.lines))
    return 0


def cmd_update(args) -> int:
    target = Path(args.target).resolve()
    agents: set[str] = set()
    for rel_dir in (".claude/skills", ".agents/skills"):
        root = target / rel_dir
        if (root / ".skillpack-manifest.json").exists():
            agents |= set(Manifest.load(root, layout_of(rel_dir)).agents)
    if not agents:
        raise SkillpackError("no skillpack manifest in the target; run `skillpack adopt` or `install` first")
    args.agents = ",".join(sorted(agents & set(AGENTS)))
    return cmd_install(args)


def cmd_check(args) -> int:
    source, catalog, skills, templates = _ctx(args)
    report = check(source, templates, catalog, skills, Path(args.target))
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    lines = format_check(report, args.verbose)
    if args.quiet:
        actionable = any(k in ACTIONABLE for r in report["roots"] for k in r["status"]) or \
            any(not r["manifest"] for r in report["roots"])
        if not actionable:
            return 0
    print("\n".join(lines))
    return 0 if report["roots"] else 1


def cmd_adopt(args) -> int:
    source, catalog, skills, templates = _ctx(args)
    print("\n".join(adopt(source, templates, catalog, skills, Path(args.target), dry=args.dry_run).lines))
    return 0


def cmd_acknowledge(args) -> int:
    names = [n.strip() for n in args.skills.split(",") if n.strip()]
    print("\n".join(acknowledge(Path(args.target), names, dry=args.dry_run).lines))
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--source", default=str(DEFAULT_SOURCE), help="master skills folder (default: %(default)s)")
    common.add_argument("--catalog", help="catalog.json (default: next to the skills folder)")
    common.add_argument("--templates", help="templates folder (default: next to the skills folder)")
    p = argparse.ArgumentParser(prog="skillpack", description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("\n\n", 1)[1])
    p.add_argument("--version", action="version", version=f"skillpack {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", parents=[common], help="list skills by tier")
    sub.add_parser("agents", parents=[common], help="show which folders and instruction files each agent reads")
    v = sub.add_parser("validate", parents=[common], help="check skills against the spec and library conventions")
    v.add_argument("-v", "--verbose", action="store_true")
    v.add_argument("-q", "--quiet", action="store_true", help="hide warnings")
    v.add_argument("--strict", action="store_true", help="treat warnings as failures")
    b = sub.add_parser("build", parents=[common], help="regenerate skill indexes and counts in the master")
    b.add_argument("--check", action="store_true", help="exit 1 if any generated region is stale; write nothing")

    def target_args(sp, *, agents: bool):
        sp.add_argument("--target", required=True, help="project root")
        if agents:
            sp.add_argument("--agents", default="claude", help=f"comma list of {', '.join(AGENTS)}, or 'all' "
                                                               "(default: claude)")
        sp.add_argument("--skills", help="install only these skills (always-included skills still travel). Remembered for later runs; `--skills all` clears it")
        sp.add_argument("--with", dest="with_", help="also install these optional skills")
        sp.add_argument("--exclude", help="leave these out, and remember that for future runs")
        sp.add_argument("--force", action="store_true",
                        help="overwrite skills edited outside their tailoring block (the tailoring block is kept)")
        sp.add_argument("--dry-run", action="store_true", help="report what would change without writing")
        g = sp.add_mutually_exclusive_group()
        g.add_argument("--no-instructions", action="store_true", help="do not write the CLAUDE.md block")
        g.add_argument("--instructions", action="store_true", help="write the CLAUDE.md block (default for new installs)")
        sp.add_argument("--dogfood", action="store_true", help=argparse.SUPPRESS)

    target_args(sub.add_parser("install", parents=[common], help="install the library into a project"), agents=True)
    target_args(sub.add_parser("update", parents=[common], help="re-install for the agents in the manifest"),
                agents=False)
    c = sub.add_parser("check", parents=[common], help="report drift between a project and the master (read-only)")
    c.add_argument("--target", required=True)
    c.add_argument("-v", "--verbose", action="store_true", help="list up-to-date skills by name too")
    c.add_argument("-q", "--quiet", action="store_true", help="print nothing unless something needs attention")
    c.add_argument("--json", action="store_true", help="machine-readable report (used by the drift hook)")
    a = sub.add_parser("adopt", parents=[common], help="start managing an existing project copy")
    a.add_argument("--target", required=True)
    a.add_argument("--dry-run", action="store_true")
    k = sub.add_parser("acknowledge", parents=[common], help="mark project-only skills as deliberate")
    k.add_argument("--target", required=True)
    k.add_argument("--skills", required=True)
    k.add_argument("--dry-run", action="store_true")
    return p


COMMANDS = {"list": cmd_list, "agents": cmd_agents, "validate": cmd_validate, "build": cmd_build,
            "install": cmd_install, "update": cmd_update, "check": cmd_check, "adopt": cmd_adopt,
            "acknowledge": cmd_acknowledge}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.cmd](args)
    except SkillpackError as exc:
        print(f"skillpack: error: {exc}", file=sys.stderr)
        return 2
