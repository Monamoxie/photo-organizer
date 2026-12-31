#!/bin/sh
# Double-click to run. Run it after uploading an exported album.
cd "$(dirname "$0")/.." || exit 1
"${PHOTO_ORGANIZER_PYTHON:-$HOME/.local/share/uv/tools/osxphotos/bin/python}" -B -m photo_organizer audit
echo
printf 'Press Return to close. '
read -r _
