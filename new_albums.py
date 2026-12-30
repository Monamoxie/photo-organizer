"""List the albums that are new since you last looked, ready to paste into your sheet.

It remembers the albums it has already shown you (in known-albums.json). Each run it reads
your library, prints the albums that are not in that memory as rows of
"Album, Status, Items", and copies them to the clipboard. Paste them at the bottom of the
sheet. Albums that were already listed but have gained photos are shown separately.

The first time, it starts from your last photo-preview.txt (the list you pasted into the
sheet), so only albums created after that appear. Nothing in Photos is changed.
"""

import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
KNOWN = HERE / "known-albums.json"
PREVIEW = HERE / "photo-preview.txt"
IGNORED = {"To delete", "Uploaded"}  # helper albums, not worth listing
LINE = re.compile(r"^\s{2,}(.+?)\s{2,}\((\d+)\)\s*$")


def parse_preview(text):
    """{album: count} from the "YOUR CURRENT ALBUMS" part of photo-preview.txt."""
    albums = {}
    reading = False
    for line in text.splitlines():
        if line.startswith("YOUR CURRENT ALBUMS"):
            reading = True
        elif line.startswith("NEW ALBUMS"):
            reading = False
        elif reading:
            match = LINE.match(line)
            if match:
                albums[match.group(1).strip()] = int(match.group(2))
    return albums


def compare(known, current):
    """(new, grown): albums not seen before, and albums that now hold more photos than before."""
    new = sorted((name, count) for name, count in current.items() if name not in known and name not in IGNORED)
    grown = sorted(
        (name, known[name], count) for name, count in current.items() if name in known and count > known[name]
    )
    return new, grown


def as_rows(new):
    """Tab-separated rows: Album, Status, Items. Pastes into the sheet's first three columns."""
    return "\n".join(f"{name}\tTo do\t{count}" for name, count in new)


def main():
    from organize import read_library

    if KNOWN.exists():
        known = json.loads(KNOWN.read_text(encoding="utf-8"))
    elif PREVIEW.exists():
        known = parse_preview(PREVIEW.read_text(encoding="utf-8"))
        print(f"No memory yet. Starting from your last photo-preview.txt ({len(known)} albums).")
    else:
        known = {}
        print("No memory and no photo-preview.txt, so every album will look new.")

    print("Reading your library. This can take a few minutes...")
    _, existing = read_library()
    current = dict(existing)
    new, grown = compare(known, current)

    print()
    if not new and not grown:
        print("Nothing new since last time.")
    if new:
        print(f"{len(new)} new albums (copied to the clipboard, ready to paste at the bottom of the sheet):")
        for name, count in new:
            print(f"    {name}  ({count})")
        subprocess.run(["pbcopy"], input=as_rows(new).encode("utf-8"))
    if grown:
        print()
        print("Albums already in your sheet that have gained photos (set them back to To do if needed):")
        for name, before, now in grown:
            print(f"    {name}  ({before} -> {now}, +{now - before})")

    if new or grown:
        print()
        answer = input("Have you pasted them into the sheet? Remember them now (yes/no) > ").strip().casefold()
        if answer in ("y", "yes"):
            KNOWN.write_text(json.dumps(current, indent=1, ensure_ascii=False), encoding="utf-8")
            print("Remembered.")
        else:
            print("Not remembered. They will be listed again next time.")
    else:
        KNOWN.write_text(json.dumps(current, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
