#!/bin/sh
# Agent OS Kit installer (macOS / Linux / WSL). Shows every change, then asks before writing.
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"
PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then echo "Python 3.10+ is required: https://www.python.org/downloads/"; exit 1; fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || { echo "Python 3.10+ is required."; exit 1; }
"$PY" "$KIT/scripts/aos.py" install "$@"
printf "\nApply these changes? [y/N] "; read -r ok
case "$ok" in y|Y|yes) "$PY" "$KIT/scripts/aos.py" install --yes "$@";; *) echo "Nothing changed."; exit 0;; esac
printf '\nNext: open your agent in a project and say "set up agent os" (or run: aos onboard).\n'
