"""Sort the Photos library into folders and albums by place and year.

Shows a preview first and asks before creating anything. Only creates folders and
albums and adds photos to them; nothing is deleted or edited.
"""

import argparse
import bisect
import pathlib
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from photo_organizer import config

CONFIG = config.load()
FOLDERS = CONFIG["folders"]
PLACES = FOLDERS["places"]
NO_LOCATION = FOLDERS["no_location"]
SCREENSHOTS = FOLDERS["screenshots"]
UNKNOWN = FOLDERS["unknown_place"]
MANAGED = (PLACES, NO_LOCATION, SCREENSHOTS)


@dataclass
class Item:
    uuid: str
    date: datetime
    has_location: bool = False
    country: Optional[str] = None
    city: Optional[str] = None
    screenshot: bool = False
    placed: bool = False  # already in an album under one of the folders this tool manages
    state: Optional[str] = None
    county: Optional[str] = None

    def values(self, levels):
        """The place name at each level, broadest first. A missing one is None."""
        return [getattr(self, level) for level in levels]


def clean(name):
    # a "/" would read as a folder separator
    return name.replace("/", "-").strip() if name else None


def nearest_place(item, located, times, window, levels):
    """Place of the closest located photo, if the neighbours either side agree."""
    now = item.date.timestamp()
    i = bisect.bisect_left(times, now)
    near = [
        (abs(times[j] - now), located[j])
        for j in (i - 1, i)
        if 0 <= j < len(times) and abs(times[j] - now) <= window
    ]
    if not near or len({tuple(n.values(levels)) for _, n in near}) > 1:
        return None
    return min(near, key=lambda pair: pair[0])[1]


def build_plan(items, min_size=None, hours=None, cfg=None):
    """Return {(folder path, album name): [uuid]} for photos not yet placed."""
    cfg = cfg or CONFIG
    levels = cfg["levels"]
    names = cfg["album_names"]
    min_size = cfg["min_items_per_city"] if min_size is None else min_size
    hours = cfg["guess_within_hours"] if hours is None else hours

    def known(item):
        return item.has_location and item.values(levels)[0] and not item.screenshot

    located = sorted((i for i in items if known(i)), key=lambda i: i.date.timestamp())
    times = [i.date.timestamp() for i in located]

    guesses = {}
    for item in items:
        if not item.has_location and not item.screenshot:
            match = nearest_place(item, located, times, hours * 3600, levels)
            if match:
                guesses[item.uuid] = match

    # Counts include photos already placed, so album names stay the same on a second run.
    sizes = Counter((tuple(i.values(levels)), i.date.year) for i in located)
    guess_sizes = Counter(
        (tuple(guesses[i.uuid].values(levels)), i.date.year) for i in items if i.uuid in guesses
    )

    def place_album(values, year, counts, kind):
        fields = {level: "" for level in levels}
        if all(values) and counts[(tuple(values), year)] >= min_size:
            fields.update(zip(levels, values))
            return (PLACES, *values), names[kind].format(year=year, **fields)
        # Too few photos, or the narrowest levels are unknown: file under the deepest known folder.
        parent = values[:-1] if all(values) else values[: values.index(None)]
        fields.update(zip(levels, parent))
        return (PLACES, *parent), names["other"].format(year=year, parent=parent[-1], **fields)

    plan = defaultdict(list)
    for item in sorted(items, key=lambda i: i.date.timestamp()):
        if item.placed:
            continue
        year = item.date.year
        if item.screenshot:
            key = ((SCREENSHOTS,), names["screenshots"].format(year=year))
        elif item.has_location:
            if item.values(levels)[0]:
                key = place_album(item.values(levels), year, sizes, "place")
            else:
                key = ((PLACES, UNKNOWN), names["unknown_place"].format(year=year))
        elif item.uuid in guesses:
            guess = guesses[item.uuid]
            key = place_album(guess.values(levels), year, guess_sizes, "guess")
        else:
            key = ((NO_LOCATION,), names["no_location"].format(year=year))
        plan[key].append(item.uuid)
    return dict(plan)


def read_library():
    import osxphotos
    from osxphotos.utils import get_system_library_path

    default = pathlib.Path.home() / "Pictures" / "Photos Library.photoslibrary"
    library = get_system_library_path() or str(default)
    print(f"Library: {library}")
    db = osxphotos.PhotosDB(dbfile=library)
    items = []
    existing = Counter()
    for photo in db.photos():
        if photo.hidden or photo.intrash or photo.shared:
            continue
        if photo.syndicated and not photo.saved_to_library:
            continue
        placed = False
        for album in photo.album_info:
            folders = list(album.folder_names)
            existing["/".join(folders + [album.title or ""])] += 1
            if folders and folders[0] in MANAGED:
                placed = True
        latitude, longitude = photo.location
        item = Item(
            uuid=photo.uuid,
            date=photo.date,
            has_location=latitude is not None and longitude is not None,
            screenshot=photo.screenshot,
            placed=placed,
        )
        place = photo.place
        if item.has_location and place:
            address = place.address
            item.country = clean(address.country)
            item.state = clean(address.state_province)
            item.county = clean(address.sub_administrative_area)
            item.city = clean(address.city or address.sub_administrative_area)
        items.append(item)
    return items, existing


def write_preview(path, plan, existing):
    lines = ["NEW ALBUMS (name, number of items)", ""]
    last = None
    for (folders, name), uuids in sorted(plan.items()):
        if folders != last:
            lines += ["", "/".join(folders)]
            last = folders
        lines.append(f"    {name}  ({len(uuids)})")
    lines += ["", "", "YOUR CURRENT ALBUMS (left as they are)", ""]
    lines += [f"    {name}  ({count})" for name, count in sorted(existing.items())]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# Photos asks to confirm each add, so photos go in as few batches as possible.
ADD_SCRIPT = """
on run {albumID, itemIDs}
    with timeout of 3600 seconds
        tell application "Photos"
            set found to {}
            repeat with itemID in itemIDs
                try
                    set end of found to media item id (contents of itemID)
                end try
            end repeat
            if found is not {} then add found to album id albumID
            return count of found
        end tell
    end timeout
end run
"""
BATCH = 1000


def add_to_album(album, uuids):
    """Add photos in batches. Returns the number Photos could not find."""
    from applescript import AppleScript
    from photoscript import UUID_SUFFIX_PHOTO

    script = AppleScript(ADD_SCRIPT)
    ids = [uuid + UUID_SUFFIX_PHOTO for uuid in uuids]
    added = 0
    for start in range(0, len(ids), BATCH):
        added += script.run(album.id, ids[start : start + BATCH])
    return len(ids) - added


def apply_plan(plan):
    import photoscript

    library = photoscript.PhotosLibrary()
    failed = 0
    for number, ((folders, name), uuids) in enumerate(sorted(plan.items()), 1):
        print(f"[{number}/{len(plan)}] {'/'.join(folders)}/{name} ({len(uuids)})")
        album = library.make_album_folders(name, list(folders))
        failed += add_to_album(album, uuids)
    return failed


def pick(plan, answer):
    """The part of the plan the answer names: "all" or one album name."""
    wanted = answer.casefold()
    return {
        key: uuids
        for key, uuids in plan.items()
        if wanted in ("all", key[1].casefold())
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min", type=int, default=None, help="items a city needs in a year to get its own album")
    parser.add_argument("--hours", type=float, default=None, help="how close in time a photo must be to guess its place")
    args = parser.parse_args()

    from photo_organizer.new_albums import load_known, report

    known = load_known()  # before the preview file is rewritten below
    print("Reading your library. This can take a few minutes...")
    items, existing = read_library()
    plan = build_plan(items, args.min, args.hours)

    preview = config.data_folder() / "photo-preview.txt"
    preview.parent.mkdir(parents=True, exist_ok=True)
    write_preview(preview, plan, existing)
    total = sum(len(uuids) for uuids in plan.values())
    print(f"{len(plan)} albums, {total} items.")
    print("Nothing in Photos has changed yet. Opening the list of new albums...")
    subprocess.run(["open", "-e", str(preview)])  # -e opens it in TextEdit
    report(existing, plan, known)  # new albums since last time, copied for your sheet

    while plan:
        print()
        print("What next?")
        print("  - type an album name from the list to create just that one")
        print("  - type all to create every album")
        print("  - press Return to quit")
        answer = input("> ").strip()
        if not answer:
            return
        chosen = pick(plan, answer)
        if not chosen:
            print("No album has that name. Copy it from the list, without the count.")
            continue
        failed = apply_plan(chosen)
        print(f"Done. {failed} items could not be added.")
        for key in chosen:
            del plan[key]


if __name__ == "__main__":
    sys.exit(main())
