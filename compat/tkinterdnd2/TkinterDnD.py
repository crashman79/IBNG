"""Expose ``TkinterDnD.Tk`` so ``from tkinterdnd2 import TkinterDnD`` works.

Mirrors the real package's layout; see ``__init__.py`` for why this shim
exists.
"""

from . import Tk  # noqa: F401
