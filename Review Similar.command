#!/bin/sh
# Double-click to review similar shots from one album, side by side.
"$HOME/.local/share/uv/tools/osxphotos/bin/python" -B "$(dirname "$0")/review_similar.py"
echo
printf 'Press Return to close. '
read -r _
