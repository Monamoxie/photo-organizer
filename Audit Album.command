#!/bin/sh
# Double-click after you have uploaded an exported album.
"$HOME/.local/share/uv/tools/osxphotos/bin/python" -B "$(dirname "$0")/audit_album.py"
echo
printf 'Press Return to close. '
read -r _
