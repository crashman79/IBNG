"""No-drag-and-drop stand-in for the ``tkinterdnd2`` package.

Why this exists
---------------
IBNG registers one drop target (the "choose or drop" button) through the
``tkinterdnd2`` extension. tkinterdnd2 0.7.0 ships prebuilt tkdnd binaries
that abort the whole process on Tcl/Tk 9.0:

    [xcb] Unknown sequence number while appending request
    python: xcb_io.c:166: append_pending_request: ... Assertion failed

So on such systems the app cannot start at all, even though drag-and-drop is
a convenience and the file dialog does the same job.

``run.sh`` preflights the real extension and only puts this directory on
``PYTHONPATH`` when it is unusable, so the real package wins wherever it
works. Nothing here is imported on healthy installs.
"""

import tkinter


def _no_dnd(self, *args, **kwargs):
    """Accept and ignore drag-and-drop registration/binding calls."""
    return None


for _method in ("drop_target_register", "drag_source_register", "dnd_bind"):
    if not hasattr(tkinter.BaseWidget, _method):
        setattr(tkinter.BaseWidget, _method, _no_dnd)


class Tk(tkinter.Tk):
    """Plain Tk window exposing the API surface IBNG expects."""


DND_FILES = "DND_Files"
DND_TEXT = "DND_Text"
DND_ALL = "DND_All"

TkdndVersion = None


def _require(tkroot):
    return None
