#!/bin/sh
# Double-click to run.
cd "$(dirname "$0")/.." || exit 1
PY="${PHOTO_ORGANIZER_PYTHON:-$HOME/.local/share/uv/tools/osxphotos/bin/python}"
[ -x "$PY" ] || PY=python3
"$PY" -B -m photo_organizer organise
echo
printf 'Press Return to close. '
read -r _
