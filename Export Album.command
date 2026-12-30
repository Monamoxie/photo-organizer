#!/bin/sh
# Double-click to run. Exports one album's originals to a folder on the Desktop.
"$HOME/.local/share/uv/tools/osxphotos/bin/python" -B "$(dirname "$0")/export_album.py"
echo
printf 'Press Return to close. '
read -r _
