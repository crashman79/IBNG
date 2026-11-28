#!/usr/bin/env python3
"""Launch IBNG with a window sized for the monitor under the pointer.

IBNG sizes its window from ``winfo_screenwidth()/winfo_screenheight()``, i.e.
the whole X screen, and centres it on that. Single monitor that is fine; under
XWayland the X screen is the union of every monitor (6560x2560 on this desk),
so the app asks for 4373x1706 and the splash content lands on another monitor
or off-screen - a correctly decorated but apparently empty window.

Rather than patch that call site, intercept ``wm_geometry`` and rewrite it to
fit the monitor under the pointer, keeping upstream's 1/1.5 sizing. Other Linux
problems (tkinterdnd2/Tk 9, Python <= 3.12 threading, st_birthtime,
Image.show() in the region loop) are handled in IBNG.py itself and in run.sh;
see DEVELOPMENT.md.

Override window placement with IBNG_MONITOR="WxH+X+Y".
"""

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _monitors():
    """Active monitors as (x, y, w, h) from xrandr, or [] if unavailable."""
    override = os.environ.get("IBNG_MONITOR")
    if override:
        m = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", override.strip())
        if m:
            w, h, x, y = map(int, m.groups())
            return [(x, y, w, h)]

    try:
        out = subprocess.run(
            ["xrandr", "--listmonitors"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []

    monitors = []
    for line in out.splitlines():
        hit = re.search(r"(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)", line)
        if hit:
            w, h, x, y = map(int, hit.groups())
            monitors.append((x, y, w, h))
    return monitors


def _pick(monitors, pointer):
    """Monitor containing the pointer, else the nearest one by centre."""
    px, py = pointer
    for x, y, w, h in monitors:
        if x <= px < x + w and y <= py < y + h:
            return (x, y, w, h)
    return min(
        monitors,
        key=lambda m: (m[0] + m[2] / 2 - px) ** 2 + (m[1] + m[3] / 2 - py) ** 2,
    )


def _fit(root, requested):
    """Rewrite a geometry string so it fits the pointer's monitor."""
    spec = re.fullmatch(r"(\d+)x(\d+)([+-]\d+[+-]\d+)?", requested.strip())
    if not spec:
        return requested
    width, height = int(spec.group(1)), int(spec.group(2))

    monitors = _monitors()
    if not monitors:
        return requested
    x, y, mw, mh = _pick(monitors, root.winfo_pointerxy())

    # Upstream's window is screen/1.5; do the same per monitor, never growing
    # past what was requested and never exceeding the monitor.
    width = min(width, mw * 2 // 3)
    height = min(height, mh * 2 // 3)
    pos_x = x + (mw - width) // 2
    pos_y = y + (mh - height) // 2
    return f"{width}x{height}+{pos_x}+{pos_y}"


def install():
    import tkinter


    original = tkinter.Wm.wm_geometry

    def wm_geometry(self, newGeometry=None):
        if isinstance(newGeometry, str) and newGeometry.strip():
            try:
                newGeometry = _fit(self, newGeometry)
            except Exception:  # geometry is cosmetic; never break launch
                pass
        return original(self, newGeometry)

    # tkinter aliases ``geometry = wm_geometry`` in the class body, so the alias
    # keeps pointing at the original function; replace both names.
    tkinter.Wm.wm_geometry = wm_geometry
    tkinter.Wm.geometry = wm_geometry
    # The app calls IBNGWindow.geometry(...), which now routes through _fit.


def main():
    install()
    app = os.path.join(HERE, "IBNG.py")
    sys.argv = [app] + sys.argv[1:]
    code = compile(open(app, encoding="utf-8").read(), app, "exec")
    globals_dict = {
        "__name__": "__main__",
        "__file__": app,
        "__builtins__": __builtins__,
    }
    exec(code, globals_dict)  # noqa: S102 - upstream has no import guard


if __name__ == "__main__":
    main()
