#!/bin/sh
# Double-click to run. Copies one album's originals to a folder for uploading.
cd "$(dirname "$0")/.." || exit 1
"${PHOTO_ORGANIZER_PYTHON:-$HOME/.local/share/uv/tools/osxphotos/bin/python}" -B -m photo_organizer export
echo
printf 'Press Return to close. '
read -r _
