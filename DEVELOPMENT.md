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

First launch creates `.venv` (Python **3.13** via `uv`), installs
`requirements.txt`, then starts `launch.py`, which execs `IBNG.py`. Override the
interpreter with `PYTHON_BIN=...`.

`run.sh` exists because upstream's entry point (`python IBNG.py`) needs three
environment workarounds: Tk 9 drag-and-drop, Python 3.13 threading, and window
sizing. See "Linux bring-up" below.

## Update from upstream

```bash
./update.sh --check   # is there anything new?
./update.sh           # merge upstream/main, reinstall deps, push to origin
```

It refuses to run on a dirty tree, merges (never resets), so local work
survives, and pushes the merge to `origin`.

**This fork now edits `IBNG.py`** (four upstream bugs, below). If upstream ever
touches the same regions, git will report a normal conflict — keep our version
of the fixed functions (`CreateImageByNumber`, `GetImageCreationTime`, the
`CreatedImages` sort keys) and re-apply anything new upstream added around them.

## What this fork adds

| Path | Purpose |
|---|---|
| `run.sh` | venv bootstrap (Python 3.13) + tkdnd preflight + launcher |
| `launch.py` | execs `IBNG.py` with a window sized for the pointer's monitor |
| `update.sh` | upstream sync (merge + push) |
| `requirements.txt` | pinned deps (upstream ships none) |
| `tools/check_tkdnd.py` | probe whether the real tkdnd loads (it aborts, not raises) |
| `compat/tkinterdnd2/` | API-compatible shim, drag-and-drop disabled |
| `.gitignore` | ignores `.venv/` and the app's `Cash/` state |
| `IBNG.py` (edited) | Linux corrections + a vectorised region/label pass |

## Pipeline (what the four "processing" outputs actually are)

Driven by `OpenProcessCreationWindow()`, one worker thread per stage, in order:

1. **Image statistics** (`CreateImageStatistics`) — maps each of the image's
   quantized colors to the nearest stock paint color, accumulating percentages;
   writes `ImageStatistic.txt`. Adds `time.sleep(3)` + `time.sleep(1)`.
2. **Palette** (`CreatePalette`) — one canvas `1010*len(colors)-100` wide,
   `3620` tall, with a swatch per color; writes `PalettesForImageByNumber.png`.
3. **Stock image color** (`CreateStockImageColor`) — recolors the image with the
   matched stock colors; writes `StockImageColor.png`.
4. **Image by number** (`CreateImageByNumber`) — for each color: connected
   regions, a printed number inside every region larger than 25 px, then black
   outlines. Writes `ImageByNumber.png` plus three thumbnail button images.

Input is quantized to 16 colors at load (`IBNG.py`, `quantize(colors=16)`), but
the working image is **not downscaled** — a 24 MP phone photo is processed at
24 MP.

## Upstream bugs fixed in `IBNG.py`

**1. Stage 4 never finished (the "Image processing" hang).**
`SplitByElement` blackened pixels in the Pillow copy, while the `np.argwhere`
that picks the next region read `NumpySelectedToChangeImage`, which those writes
never reached (`Image.fromarray(...).copy()` gives an independent buffer). The
same pixel was rediscovered forever, and any region of ≤25 px fell through to
drawing code with `AllX`/`AllY` still unbound. Now the region is marked consumed
in both buffers and small regions `continue` before the drawing block.

**2. Debug viewers inside that loop.** Two `Image.show()` calls (one per region,
one per small part) wrote a full-size temp PNG and launched an external viewer
through `xdg-open` — hundreds of viewers on a normal photo. Removed.

**3. `os.stat(...).st_birthtime`** in eleven `CreatedImages` sorts. That
attribute is macOS/BSD/Windows only; on Linux the UI raised `AttributeError` as
soon as one result folder existed. Replaced with `GetImageCreationTime()`, which
falls back to `st_ctime`.

**4. Stage 4 rewritten for speed.** The old per-pixel Python BFS plus an
`argwhere` scan per region is replaced by `cv2.connectedComponentsWithStats`
(4-connectivity, same regions), numpy longest-run placement for the numbers, and
one numpy paint for the outlines. Numbers keep the old font, size and the "one
label per ~20 % of the region's long side" rule. The per-color `ContourImage.save`
and debug `print`s are gone; the PNG is written once.

Measured on a synthetic 2000x1500 / 12 MP image (16 colors, `time.sleep`
neutralised):

| Stage | before | after |
|---|---|---|
| 1 palette build (in thread) | ~5.2 s | 5.2 s |
| 2 statistics | ~0 s | ~0 s |
| 3 palette canvas | 1.8 s | 1.8 s |
| 4 stock image | 2.3 s | 2.3 s |
| 5 image by number | **never completes** (>2 min, killed) | 2.6 s (2.3 s at 12 MP) |

The end-to-end run through the real window, threads and `after()` callbacks
completes in ~12 s including stage 1.

## Linux bring-up (why Python 3.13 and the shim)

**Tk from worker threads.** `IBNG.py` creates `ImageTk.PhotoImage` objects and
calls `IBNGWindow.after()` from worker threads. Under Tcl/Tk 9 that is only
correct in Python ≥ 3.13; 3.11/3.12 execute those calls in the wrong interpreter
and fail with `TclError: image type "photo" does not exist` / `NULL main
window`, which leaves the spinner running forever. Verified with the same
snippet on 3.11/3.12/3.13. `run.sh` therefore pins 3.13.

**tkinterdnd2 vs Tk 9.** `tkinterdnd2` 0.7.0 (latest) ships prebuilt `tkdnd`
binaries that abort the interpreter on Tcl/Tk 9.0 (Arch/EndeavourOS, Tk 9.0.3):

```
[xcb] Unknown sequence number while appending request
python: xcb_io.c:166: append_pending_request: ... Assertion failed
```

The app imports it at module level and builds its root from
`TkinterDnD.Tk()`, so it dies before any UI appears. Drag-and-drop is used by one
widget (the "choose or drop" button, `IBNG.py:1022`), so `run.sh` probes tkdnd
in a throwaway process and, when it aborts, prepends `compat/tkinterdnd2` to
`PYTHONPATH` (same API, no-op `drop_target_register`/`dnd_bind`). The file dialog
path still works.

- Force the shim: `IBNG_FORCE_NO_DND=1 ./run.sh`
- Force the real extension: `IBNG_FORCE_DND=1 ./run.sh`
- Probe cache: `.venv/.tkdnd-status` (keyed on Tk version; deleted by `update.sh`)
- Future fix: if tkinterdnd2 ships a working Tk 9 build the probe flips to `ok`
  and the shim stops being used.

## Multi-monitor / XWayland sizing (blank window)

Symptom: the window opens with normal decorations but looks empty. Cause:
`IBNG.py` sizes its window from `winfo_screenwidth()/screenheight()` — the whole
X screen — and centres it there. Under XWayland that screen is the union of every
monitor, so this three-monitor desk reports 6560x2560 and the app opens
4373x1706 with the splash content drawn near the middle of *that* window, on
another monitor or past every edge.

`launch.py` intercepts `tkinter.Wm.geometry`/`wm_geometry` (tkinter aliases the
two in the class body, so both must be patched) and rewrites the request to the
pointer monitor's size/1.5. Upstream's ratio is preserved.

- Force a monitor with `IBNG_MONITOR="2560x1440+1440+892" ./run.sh`.
- `xrandr --listmonitors` shows the values; without `xrandr` the rewrite is
  skipped and behaviour is upstream's.

## Runtime state

The app creates `Cash/` beside `IBNG.py`: `SystemLanguage.txt`,
`StockColorsSets.txt`, `DownloadFileFormat.txt`, and output in
`Cash/ResultsFiles/<image name>/` (7 files per finished run). It is gitignored.

Beware: the tail of `CreateImageByNumber` **deletes any results folder with
fewer than 5 files**, i.e. aborted runs clean themselves up.

## Remaining optimisation opportunities (not done)

- Downscale the working image before processing. Everything downstream is
  linear in pixels and the printed output is far coarser than a phone photo;
  capping the long edge (~2000 px) would cut stages 3-4 most.
- Cache asset loads. Stage 1 and `CreatePalette` reopen the same
  `English/*.png` masks and `arialbd.ttf` hundreds of times per run (open inside
  per-color loops). A small dict cache is worth ~1-2 s.
- Remove the `time.sleep(3)` / `time.sleep(1)` calls in stages 2-4 (~6 s of
  pure delay, presumably to make progress feel real).
- `CreateStockImageColor` does a full-image `np.all(...)` per color plus a
  Python loop per matching pixel; a precomputed label map / palette lookup would
  make it O(pixels) total instead of O(pixels × colors).
- `IBNGWindow.after()` from worker threads is legal from 3.13 but still fragile;
  a queue + `after()` poll on the main thread would be the proper design.

## Code notes for future work

- `IBNG.py` runs at import time (`OpenStartWindow()` then `mainloop()` at the
  bottom); there is no `if __name__ == "__main__"` guard.
- Paths resolve from `ApplicationPath` (frozen exe dir, else `__file__`), and
  assets are read from `English/` and `Ukrainian/` under it. `__file__` must be
  absolute or `ApplicationPath` becomes `''` and the app writes to `/Cash`.
- `import ctypes` is unused; `matplotlib.font_manager` is imported but appears
  to serve no purpose. Neither is worth patching.
- `sys.excepthook` is `IBNGExcepthook()`, which takes no arguments, so a real
  uncaught exception produces `TypeError: IBNGExcepthook() takes 0 positional
  arguments` instead of a traceback.
