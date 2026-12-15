"""PyInstaller entry point for the Windows build (windowed, no console)."""

import multiprocessing
import sys
from pathlib import Path

# When frozen, PyInstaller puts bundled modules on sys.path already;
# when run from source for a quick check, add the project root.
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.main import main  # noqa: E402

if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
