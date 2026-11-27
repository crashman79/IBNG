# IBNG — local fork notes

Fork of [DmitroKDS/IBNG](https://github.com/DmitroKDS/IBNG) ("Image by Numbers
Generator"): a Tkinter tool that turns a photo into a paint-by-numbers template
plus a numbered color palette.

- `origin` — <https://github.com/crashman79/IBNG> (this fork)
- `upstream` — <https://github.com/DmitroKDS/IBNG> (7 commits, one 271 KB
  `IBNG.py`, English/Ukrainian asset sets)

Upstream is a personal project: it has **no license file**, so all rights are
reserved by default. Treat this checkout as private experimentation; do not
redistribute builds or assets without permission.

## Run

```bash
./run.sh
```

First launch creates `.venv` (Python 3.11 via `uv`), installs
`requirements.txt`, then starts `launch.py`, which execs the untouched
`IBNG.py`. Override the interpreter with `PYTHON_BIN=...`.

Upstream has no entry point of its own beyond `python IBNG.py`; `run.sh` exists
because of the Tk 9 problem below.

## Update from upstream

```bash
./update.sh --check   # is there anything new?
./update.sh           # merge upstream/main, reinstall deps, push to origin
```

It refuses to run on a dirty tree, merges (never resets), so the files below
survive upstream changes, and pushes the merge to `origin`. If upstream edits
`README.md` or `IBNG.py`, the merge is clean — this fork does not touch
`IBNG.py`.

## What this fork adds

| Path | Purpose |
|---|---|
| `run.sh` | venv bootstrap + launcher with tkdnd preflight |
| `launch.py` | starts `IBNG.py` with a window sized for the pointer's monitor |
| `update.sh` | upstream sync (merge + push) |
| `requirements.txt` | pinned deps (upstream ships none) |
| `tools/check_tkdnd.py` | probe whether the real tkdnd loads |
| `compat/tkinterdnd2/` | API-compatible shim, drag-and-drop disabled |
| `.gitignore` | ignores `.venv/` and the app's `Cash/` state |

The single `README.md` note pointing here is the only upstream file touched;
keep it that way so merges stay trivial.

## Multi-monitor / XWayland sizing (blank window)

Symptom: the window opens with normal decorations but looks empty/off-white.
Cause: `IBNG.py` sizes its window from `winfo_screenwidth()/screenheight()` —
the whole X screen — and centres it there. Under XWayland that screen is the
union of every monitor, so this three-monitor desk reports 6560x2560 and the app
opens 4373x1706 with the splash content drawn near the middle of *that* window,
which is on a different monitor (or beyond the edge of all of them). Widgets are
created and mapped; you just never see them.

`launch.py` fixes it without touching `IBNG.py`: it replaces
`tkinter.Wm.geometry`/`wm_geometry` (tkinter aliases the two, so both must be
patched) and rewrites the requested geometry to that monitor's size/1.5,
centred on the monitor under the pointer. Upstream's sizing ratio is preserved,
so the layout is unchanged on a single monitor.

- Force a monitor with `IBNG_MONITOR="2560x1440+1440+892" ./run.sh`.
- `xrandr --listmonitors` shows the available values; without `xrandr` the
  rewrite is skipped and behaviour is upstream's.

## Linux/Tk 9 caveat (the reason `run.sh` exists)

`tkinterdnd2` 0.7.0 is the latest release and its prebuilt `tkdnd` binaries
abort the interpreter on Tcl/Tk 9.0 (what Arch/EndeavourOS ships, via Tk 9.0.3):

```
[xcb] Unknown sequence number while appending request
python: xcb_io.c:166: append_pending_request: ... Assertion failed
```

The app imports `tkinterdnd2` at module level and builds its root window from
`TkinterDnD.Tk()`, so it dies before any UI appears. Drag-and-drop is used for
exactly one widget (the "choose or drop" button, `IBNG.py:1022`), so `run.sh`
probes tkdnd in a throwaway process and, when it aborts, prepends
`compat/tkinterdnd2` to `PYTHONPATH`. The shim provides `TkinterDnD.Tk`,
`DND_FILES`, and no-op `drop_target_register`/`dnd_bind`, so the file dialog
path works and only drag-and-drop is missing.

- Force the shim: `IBNG_FORCE_NO_DND=1 ./run.sh`
- Force the real extension: `IBNG_FORCE_DND=1 ./run.sh`
- Probe cache: `.venv/.tkdnd-status` (keyed on Tk version; deleted by
  `update.sh`)
- Future fix: if tkinterdnd2 ships a working Tk 9 build, the probe flips to
  `ok` and the shim silently stops being used.

## Runtime state

The app creates `Cash/` beside `IBNG.py` (or beside the frozen exe upstream
ships): `SystemLanguage.txt`, `StockColorsSets.txt`, `DownloadFileFormat.txt`,
and generated output in `Cash/ResultsFiles/<name>/`. It is gitignored — back up
that folder if you keep custom palettes.

## Code notes for future work

- `IBNG.py` runs at import time (`OpenStartWindow()` then `mainloop()` at the
  bottom); there is no `if __name__ == "__main__"` guard, so importing it
  starts the UI.
- Paths resolve from `ApplicationPath` (frozen exe dir, else `__file__`), and
  assets are read from `English/` and `Ukrainian/` under it.
- `import ctypes` is unused; `matplotlib.font_manager` is imported but appears
  to serve no purpose. Neither is worth patching (merge noise for no gain).
