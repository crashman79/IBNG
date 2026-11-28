#!/usr/bin/env bash
# Launch IBNG, creating the virtualenv on first run.
#
# Falls back to compat/tkinterdnd2 (same API, drag-and-drop disabled) when the
# real tkdnd extension cannot load - see compat/tkinterdnd2/__init__.py.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

VENV=.venv
PYTHON_BIN=${PYTHON_BIN:-python3.13}
CACHE="$VENV/.tkdnd-status"

install_deps() {
    if command -v uv >/dev/null 2>&1; then
        uv pip install --python "$VENV/bin/python" -r requirements.txt
    else
        "$VENV/bin/python" -m pip install -r requirements.txt
    fi
}

if [ ! -x "$VENV/bin/python" ]; then
    echo "Creating $VENV with $PYTHON_BIN..." >&2
    if command -v uv >/dev/null 2>&1; then
        uv venv --python "$PYTHON_BIN" "$VENV"
    else
        "$PYTHON_BIN" -m venv "$VENV"
    fi
    install_deps
elif [ requirements.txt -nt "$VENV/.deps-stamp" ]; then
    echo "requirements.txt changed, reinstalling..." >&2
    install_deps
fi
touch "$VENV/.deps-stamp"

tk_version=$("$VENV/bin/python" -c 'import tkinter; print(tkinter.TkVersion)' 2>/dev/null || echo unknown)
just_probed=0

# tkdnd status is cached per Tk version; the probe must run in its own process
# because a bad tkdnd aborts instead of raising.
if [ -n "${IBNG_FORCE_NO_DND:-}" ]; then
    status=broken
elif [ -n "${IBNG_FORCE_DND:-}" ]; then
    status=ok
elif [ -f "$CACHE" ] && [ "$(cat "$CACHE")" = "$tk_version ok" ]; then
    status=ok
elif [ -f "$CACHE" ] && [ "$(cat "$CACHE")" = "$tk_version broken" ]; then
    status=broken
else
    if timeout 20 "$VENV/bin/python" tools/check_tkdnd.py >/dev/null 2>&1; then
        status=ok
    else
        status=broken
        just_probed=1
    fi
    echo "$tk_version $status" > "$CACHE"
fi

if [ "$status" = broken ]; then
    if [ "$just_probed" -eq 1 ]; then
        echo "Drag-and-drop unavailable (tkdnd does not load on Tk $tk_version);" >&2
        echo "starting with file-dialog-only input. Set IBNG_FORCE_DND=1 to override." >&2
    fi
    export PYTHONPATH="$PWD/compat${PYTHONPATH:+:$PYTHONPATH}"
fi

exec "$VENV/bin/python" launch.py "$@"
