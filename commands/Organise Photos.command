#!/bin/sh
# Double-click to run. Sorts photos into albums by place and year.
cd "$(dirname "$0")/.." || exit 1
"${PHOTO_ORGANIZER_PYTHON:-$HOME/.local/share/uv/tools/osxphotos/bin/python}" -B -m photo_organizer organise
echo
printf 'Press Return to close. '
read -r _
