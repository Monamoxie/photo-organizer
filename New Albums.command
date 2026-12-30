#!/bin/sh
# Double-click to list albums that are new since last time, ready to paste into your sheet.
"$HOME/.local/share/uv/tools/osxphotos/bin/python" -B "$(dirname "$0")/new_albums.py"
echo
printf 'Press Return to close. '
read -r _
