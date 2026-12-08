"""Entry point for ``python tools/skillpack`` (directory execution) and ``python -m skillpack``."""
import sys
from pathlib import Path

if __package__ in (None, ""):
    # Executed as a directory: make the package importable by its own name.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skillpack.cli import main  # noqa: E402

sys.exit(main())
