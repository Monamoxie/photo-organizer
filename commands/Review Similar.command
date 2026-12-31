#!/bin/sh
# Double-click to run. Picks the best shot from groups of similar photos.
cd "$(dirname "$0")/.." || exit 1
"${PHOTO_ORGANIZER_PYTHON:-$HOME/.local/share/uv/tools/osxphotos/bin/python}" -B -m photo_organizer review
echo
printf 'Press Return to close. '
read -r _
