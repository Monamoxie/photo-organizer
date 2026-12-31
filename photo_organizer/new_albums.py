"""List the albums that are new since you last looked, as rows to paste into a spreadsheet.

Called by the organise command after it lists the proposed albums. The albums already shown
are remembered in known-albums.json. The first time, the last photo-preview.txt is the
starting point. Nothing in Photos is changed.
"""

import json
import pathlib
import re
import subprocess

from photo_organizer import config
from photo_organizer.marks import strip_mark

CONFIG = config.load()
KNOWN = config.data_folder() / "known-albums.json"
PREVIEW = config.data_folder() / "photo-preview.txt"
IGNORED = set(CONFIG["helper_albums"].values())  # helper albums are not worth listing
LINE = re.compile(r"^\s{2,}(.+?)\s{2,}\((\d+)\)\s*$")


def tidy(counts):
    """Names without stray spaces or a finished tick. Photos allows a trailing space; a sheet drops it."""
    out = {}
    for name, count in counts.items():
        key = strip_mark(name.strip())
        out[key] = out.get(key, 0) + count
    return out


def parse_preview(text):
    """{album: count} from the "YOUR CURRENT ALBUMS" part of a preview file."""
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
    """The albums shown last time. Call it before the preview file is rewritten."""
    if KNOWN.exists():
        return tidy(json.loads(KNOWN.read_text(encoding="utf-8")))
    if PREVIEW.exists():
        return parse_preview(PREVIEW.read_text(encoding="utf-8"))
    return {}


def with_plan(existing, plan):
    """The albums as they will be once the plan is applied."""
    albums = tidy(existing)
    for (folders, name), uuids in plan.items():
        label = "/".join(list(folders) + [name]).strip()
        albums[label] = albums.get(label, 0) + len(uuids)
    return albums


def compare(known, current):
    """(new, grown): albums not seen before, and albums that now hold more photos."""
    new = sorted((name, count) for name, count in current.items() if name not in known and name not in IGNORED)
    grown = sorted(
        (name, known[name], count) for name, count in current.items() if name in known and count > known[name]
    )
    return new, grown


def as_rows(new):
    """Tab-separated rows (album, status, items) that paste into the first three spreadsheet columns."""
    status = CONFIG["sheet_status"]
    return "\n".join(f"{name}\t{status}\t{count}" for name, count in new)


def remember(albums):
    KNOWN.parent.mkdir(parents=True, exist_ok=True)
    KNOWN.write_text(json.dumps(albums, indent=1, ensure_ascii=False), encoding="utf-8")


def report(existing, plan, known):
    """Print the new albums, copy them to the clipboard, and offer to remember them."""
    current = with_plan(existing, plan)
    new, grown = compare(known, current)
    print()
    if not new and not grown:
        print("No new albums since last time.")
        remember(current)
        return
    if new:
        print(f"{len(new)} new albums since last time (copied to the clipboard, ready to paste into your sheet):")
        for name, count in new:
            print(f"    {name}  ({count})")
        subprocess.run(["pbcopy"], input=as_rows(new).encode("utf-8"))
    if grown:
        print()
        print(f'Albums already in your sheet that have gained photos (set them back to "{CONFIG["sheet_status"]}" if needed):')
        for name, before, now in grown:
            print(f"    {name}  ({before} -> {now}, +{now - before})")
    print()
    answer = input("Have you pasted them into the sheet? Remember them now (yes/no) > ").strip().casefold()
    if answer in ("y", "yes"):
        remember(current)
        print("Remembered.")
    else:
        print("Not remembered. They will be listed again next time.")
