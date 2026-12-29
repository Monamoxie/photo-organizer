#!/bin/sh
# Double-click to run.
"$HOME/.local/share/uv/tools/osxphotos/bin/python" -B "$(dirname "$0")/organize.py"
echo
printf 'Press Return to close. '
read -r _
