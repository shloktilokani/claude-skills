"""Which folders and instruction files each coding agent reads."""
from __future__ import annotations

from dataclasses import dataclass

from . import SkillpackError
from .model import CLAUDE_DIR, STANDARD_DIR


@dataclass(frozen=True)
class Agent:
    key: str
    label: str
    skills_dirs: tuple[str, ...]   # project skill folders the agent scans
    instructions: str              # always-on instruction file it reads
    notes: str


AGENTS: dict[str, Agent] = {
    a.key: a
    for a in [
        Agent("claude", "Claude Code", (CLAUDE_DIR,), "CLAUDE.md",
              "Reads only .claude/skills/ and CLAUDE.md. A same-named skill in ~/.claude/skills/ wins over the project copy."),
        Agent("codex", "OpenAI Codex", (STANDARD_DIR,), "AGENTS.md",
              "Reads .agents/skills/ (cwd, parents, repo root) and AGENTS.md. Invoke a skill explicitly with $name."),
        Agent("cursor", "Cursor", (STANDARD_DIR, ".cursor/skills", CLAUDE_DIR, ".codex/skills"), "AGENTS.md",
              "Also reads .claude/skills/ for compatibility; invoke a skill explicitly with /name."),
        Agent("antigravity", "Google Antigravity", (STANDARD_DIR,), "AGENTS.md",
              "Reads .agents/skills/ (legacy .agent/skills/) plus AGENTS.md/GEMINI.md and .agents/rules/."),
        Agent("gemini", "Gemini CLI", (STANDARD_DIR, ".gemini/skills"), "GEMINI.md",
              "Reads .agents/skills/ or .gemini/skills/; GEMINI.md can import AGENTS.md with @./AGENTS.md."),
        Agent("copilot", "GitHub Copilot", (STANDARD_DIR, ".github/skills", CLAUDE_DIR), "AGENTS.md",
              "Also reads .claude/skills/; AGENTS.md is supported by the coding agent, CLI, and VS Code agent mode."),
        Agent("other", "any other Agent Skills-compatible tool", (STANDARD_DIR,), "AGENTS.md",
              "Windsurf, Roo Code, Goose, Amp, ... installs the standard layout; confirm the folder your tool scans."),
    ]
}


def parse_agents(value: str) -> list[str]:
    keys = list(AGENTS) if value.strip().lower() == "all" else [k.strip().lower() for k in value.split(",") if k.strip()]
    unknown = [k for k in keys if k not in AGENTS]
    if unknown or not keys:
        raise SkillpackError(f"unknown agent(s): {', '.join(unknown) or '(none)'}; choose from {', '.join(AGENTS)} or 'all'")
    return list(dict.fromkeys(keys))


def resolve_layout(agent_keys: list[str]) -> tuple[list[str], list[str]]:
    """Decide which skill folders to write, and collect honest warnings about the combination."""
    chosen = set(agent_keys)
    dirs, warnings = [], []
    if "claude" in chosen:
        dirs.append(CLAUDE_DIR)
    needs_standard = bool(chosen & {"codex", "antigravity", "gemini", "other"}) or (
        bool(chosen & {"cursor", "copilot"}) and "claude" not in chosen)
    if needs_standard:
        dirs.append(STANDARD_DIR)
    if "claude" in chosen and needs_standard:
        dup = sorted(AGENTS[k].label for k in chosen & {"cursor", "copilot"})
        if dup:
            warnings.append(f"{' and '.join(dup)} scan both {CLAUDE_DIR}/ and {STANDARD_DIR}/, so they will see each "
                            "skill twice (same name). If it causes noise, disable the duplicate location in that tool.")
    if "claude" in chosen and chosen & {"cursor", "copilot"} and not needs_standard:
        warnings.append(f"Cursor/Copilot will read {CLAUDE_DIR}/ directly. They require a valid `name`; the "
                        "`_orchestrator` folder has none, so they may skip it. AGENTS.md carries its routing essentials.")
    return dirs, warnings
