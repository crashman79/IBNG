#!/usr/bin/env bash
# Pull upstream (DmitroKDS/IBNG) into this fork and push the result.
#
# Usage: ./update.sh [--check]
#   --check   report whether upstream moved, change nothing
#
# Local changes are kept: upstream is merged (never reset over), so the
# compat/ launcher and scripts in this fork survive.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

check_only=0
[ "${1:-}" = "--check" ] && check_only=1

die() { echo "error: $*" >&2; exit 1; }

git rev-parse --git-dir >/dev/null 2>&1 || die "not a git checkout"

git fetch --prune --quiet upstream
git fetch --prune --quiet origin

behind=$(git rev-list --count HEAD..upstream/main)
if [ "$behind" -eq 0 ]; then
    echo "Up to date with upstream/main ($(git rev-parse --short upstream/main))."
    exit 0
fi

if [ "$check_only" -eq 1 ]; then
    echo "$behind upstream commit(s) not merged:"
    git log --oneline HEAD..upstream/main --no-decorate | sed 's/^/  /'
    exit 0
fi

dirty=$(git status --porcelain)
[ -z "$dirty" ] || die "working tree is dirty - commit or stash first:
$dirty"

before=$(git rev-parse HEAD)
echo "Merging $behind upstream commit(s)..."
if ! git merge --no-edit upstream/main; then
    die "merge conflict - resolve it, then run: git commit && git push origin HEAD"
fi
after=$(git rev-parse HEAD)

echo "Updated:"
git log --oneline "$before..$after" --no-decorate | sed 's/^/  /'

if [ -x .venv/bin/python ]; then
    echo "Refreshing dependencies..."
    if command -v uv >/dev/null 2>&1; then
        uv pip install --python .venv/bin/python -r requirements.txt
    else
        .venv/bin/python -m pip install -r requirements.txt
    fi
    rm -f .venv/.tkdnd-status
fi

if git push --quiet origin "HEAD:$(git rev-parse --abbrev-ref HEAD)"; then
    echo "Pushed to origin/$(git rev-parse --abbrev-ref HEAD)."
else
    echo "warning: upstream merged locally but push failed - push manually." >&2
    exit 1
fi
