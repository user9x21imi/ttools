"""Select the suite's transparent VT renderer for Windows consoles."""

from pathlib import Path
import sys


def _suite_root(module_file):
    # Source checkouts and suite-installed wheels sit at different depths.
    for root in Path(module_file).resolve().parents:
        package = root / "ttools"
        if (package / "suite.py").is_file() and (package / "vtbackend.py").is_file():
            return root
    return None


def select():
    if sys.platform == "win32":
        root = _suite_root(__file__)
        if root is not None:
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
            from ttools import vtbackend

            if vtbackend.usable():
                return vtbackend

    import curses

    return curses
