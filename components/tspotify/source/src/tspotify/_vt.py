"""Select the transparency-preserving terminal backend on Windows."""
import sys
from pathlib import Path


def select():
    import curses
    if sys.platform != "win32":
        return curses
    root = Path(__file__).resolve().parents[5]
    if (root / "ttools" / "vtbackend.py").is_file() and str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from ttools import vtbackend
        if not vtbackend.usable():
            raise OSError("no interactive console")
        sys.modules["curses"] = vtbackend
        return vtbackend
    except Exception:
        return curses
