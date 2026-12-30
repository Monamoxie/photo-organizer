"""Works out which albums are new since you last looked, as rows ready to paste into your sheet.

Organise Photos.command calls this after it lists the proposed albums. It remembers the albums
it has already shown you (in known-albums.json). The first time, it starts from your last
photo-preview.txt (the list you pasted into the sheet). Nothing in Photos is changed.
"""

import json
import pathlib
import re
import subprocess

from marks import strip_mark

HERE = pathlib.Path(__file__).resolve().parent
KNOWN = HERE / "known-albums.json"
PREVIEW = HERE / "photo-preview.txt"
IGNORED = {"To delete", "Uploaded"}  # helper albums, not worth listing
LINE = re.compile(r"^\s{2,}(.+?)\s{2,}\((\d+)\)\s*$")


def tidy(counts):
    """Album names without stray spaces or a finished-tick (Photos allows spaces, the sheet drops them)."""
    out = {}
    for name, count in counts.items():
        key = strip_mark(name.strip())
        out[key] = out.get(key, 0) + count
    return out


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
    return tidy(albums)


def load_known():
    """What was shown before. Call this before photo-preview.txt is rewritten."""
    if KNOWN.exists():
        return tidy(json.loads(KNOWN.read_text(encoding="utf-8")))
    if PREVIEW.exists():
        return parse_preview(PREVIEW.read_text(encoding="utf-8"))
    return {}


def with_plan(existing, plan):
    """The albums as they will be once the plan is applied: existing ones plus the planned ones."""
    albums = tidy(existing)
    for (folders, name), uuids in plan.items():
        label = "/".join(list(folders) + [name]).strip()
        albums[label] = albums.get(label, 0) + len(uuids)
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


def report(existing, plan, known):
    """Print the new albums, copy them for the sheet, and offer to remember them."""
    current = with_plan(existing, plan)
    new, grown = compare(known, current)
    print()
    if not new and not grown:
        print("No new albums since last time.")
        KNOWN.write_text(json.dumps(current, indent=1, ensure_ascii=False), encoding="utf-8")
        return
    if new:
        print(f"{len(new)} new albums since last time (copied to the clipboard, paste them at the bottom of your sheet):")
        for name, count in new:
            print(f"    {name}  ({count})")
        subprocess.run(["pbcopy"], input=as_rows(new).encode("utf-8"))
    if grown:
        print()
        print("Albums already in your sheet that have gained photos (set them back to To do if needed):")
        for name, before, now in grown:
            print(f"    {name}  ({before} -> {now}, +{now - before})")
    print()
    answer = input("Have you pasted them into the sheet? Remember them now (yes/no) > ").strip().casefold()
    if answer in ("y", "yes"):
        KNOWN.write_text(json.dumps(current, indent=1, ensure_ascii=False), encoding="utf-8")
        print("Remembered.")
    else:
        print("Not remembered. They will be listed again next time.")
