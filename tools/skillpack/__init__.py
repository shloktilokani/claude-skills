"""skillpack: build, validate, install, and keep in sync the Claude_Skills library.

Standard library only. Run it as ``python tools/skillpack <command>`` from anywhere.
"""

__version__ = "2.0.0"


class SkillpackError(Exception):
    """A user-facing error: printed without a traceback, exit code 2."""
