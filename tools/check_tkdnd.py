#!/usr/bin/env python3
"""Probe whether the real tkinterdnd2 extension can load in this environment.

Exit 0 when the bundled tkdnd library loads, 1 when it does not. On Tcl/Tk 9.0
with tkinterdnd2 0.7.0 the load aborts the interpreter instead of raising, so
the probe always runs in a child process; the parent just looks at its status
and keeps the "Aborted" noise off the shell.

run.sh uses this to decide whether to launch with the compat shim in compat/.
"""

import os
import subprocess
import sys

CHILD_FLAG = "TKDND_PROBE_CHILD"


def probe() -> None:
    import tkinter

    from tkinterdnd2 import TkinterDnD

    root = TkinterDnD.Tk()
    root.withdraw()
    print(root.tk.call("info", "patchlevel"), flush=True)
    # Skip teardown: a broken tkdnd can also abort inside destroy().
    os._exit(0)


def main() -> int:
    if os.environ.get(CHILD_FLAG):
        try:
            probe()
        except Exception as exc:  # noqa: BLE001 - any load failure counts
            print(f"tkdnd load failed: {exc}", file=sys.stderr)
            return 1
        return 0

    child = subprocess.run(
        [sys.executable, os.path.abspath(__file__)],
        env={**os.environ, CHILD_FLAG: "1"},
        capture_output=True,
        text=True,
    )
    if child.returncode == 0:
        print(child.stdout.strip())
        return 0
    detail = (child.stderr or child.stdout).strip()
    print(
        f"tkdnd unusable (exit {child.returncode})"
        + (f": {detail}" if detail else ""),
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
