"""Export one album's original photos and videos to a folder, ready to upload.

Photos that are in your "Uploaded" album are left out, so exporting an album again
only brings what is new. The album is optional. Nothing in Photos is changed.
"""

import argparse
import json
import pathlib
import subprocess
import sys

from photo_organizer import config
from photo_organizer.marks import strip_mark

CONFIG = config.load()
UPLOADED_ALBUM = CONFIG["helper_albums"]["uploaded"]
DEFAULT_ROOT = pathlib.Path(CONFIG["export_folder"]).expanduser()
# Small files written beside the exported photos. The audit command reads them later.
UUIDS_FILE = ".exported-uuids.txt"  # what was exported
FILES_FILE = ".exported-files.json"  # the file name each photo was exported as
ALBUM_FILE = ".exported-album.json"  # which album it came from
REPORT_FILE = ".export-report.json"  # osxphotos' own report


def label(album):
    """The album's folders and name, such as "Places/Germany/Munich/2024 Munich"."""
    return "/".join(list(album.folder_names) + [album.title or ""])


def find(labels, answer):
    """The albums an answer names: an exact path or name, else any that contain it."""
    wanted = answer.strip().casefold()
    if not wanted:
        return []
    plain = {name: strip_mark(name).casefold() for name in labels}  # a finished tick does not matter
    exact = [name for name in labels if plain[name] == wanted]
    by_title = [name for name in labels if plain[name].rsplit("/", 1)[-1] == wanted]
    if exact:
        return exact
    if by_title:
        return by_title
    return [name for name in labels if wanted in plain[name]]


def not_yet_uploaded(uuids, uploaded):
    """The photos not yet uploaded, in the album's order."""
    return [uuid for uuid in uuids if uuid not in uploaded]


def folder_name(name):
    """A safe folder name from an album label: its last part, without slashes or colons."""
    last = strip_mark(name).rsplit("/", 1)[-1].strip() or "album"
    return last.replace(":", "-")


def read_albums():
    """Return ({album: [uuid]}, {uuid: original file name}, {album: album uuid})."""
    import osxphotos
    from osxphotos.utils import get_system_library_path

    default = pathlib.Path.home() / "Pictures" / "Photos Library.photoslibrary"
    library = get_system_library_path() or str(default)
    print(f"Library: {library}")
    db = osxphotos.PhotosDB(dbfile=library)
    albums = {}
    names = {}
    album_ids = {}
    for album in db.album_info:
        photos = [p for p in album.photos if not (p.hidden or p.intrash or p.shared)]
        albums[label(album)] = [p.uuid for p in photos]
        album_ids[label(album)] = album.uuid
        names.update({p.uuid: p.original_filename for p in photos})
    return albums, names, album_ids


def export(uuids, destination, names, album=None):
    destination.mkdir(parents=True, exist_ok=True)
    (destination / UUIDS_FILE).write_text("\n".join(uuids) + "\n", encoding="utf-8")
    if album:
        (destination / ALBUM_FILE).write_text(json.dumps(album, ensure_ascii=False), encoding="utf-8")
    (destination / FILES_FILE).write_text(
        json.dumps({uuid: names.get(uuid) for uuid in uuids}, indent=1), encoding="utf-8"
    )
    tool = pathlib.Path(sys.executable).parent / "osxphotos"
    command = [
        str(tool), "export", str(destination),
        "--uuid-from-file", str(destination / UUIDS_FILE),
        "--download-missing",  # fetch originals that only live in iCloud
        "--skip-edited",  # the original, not the edited version
        "--skip-live",  # a Live Photo exports as its photo only
        "--filename", "{original_name}",  # keep the camera's file name so the audit can match it
        "--update",  # skip files already exported
        "--report", str(destination / REPORT_FILE),
    ]
    return subprocess.run(command).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("album", nargs="?", help="album name; asked for if left out")
    parser.add_argument("--to", type=pathlib.Path, default=DEFAULT_ROOT, help="folder to export into")
    args = parser.parse_args()

    print("Reading your library. This can take a few minutes...")
    albums, names, album_ids = read_albums()
    uploaded = set(albums.get(UPLOADED_ALBUM, []))

    answer = args.album
    while True:
        if answer is None:
            print()
            answer = input("Which album? Type its name, or part of it, and press Return (Return alone quits)\n> ")
            if not answer.strip():
                return 0
        matches = find(albums, answer)
        if len(matches) == 1:
            chosen = matches[0]
            break
        print("No album has that name." if not matches else "More than one album matches. Type one in full:")
        for name in matches[:15]:
            print(f"    {name}  ({len(albums[name])})")
        if len(matches) > 15:
            print(f"    ... and {len(matches) - 15} more")
        answer = None if args.album is None else ""
        if args.album is not None:
            return 1

    todo = not_yet_uploaded(albums[chosen], uploaded)
    done = len(albums[chosen]) - len(todo)
    print(f'"{chosen}" has {len(albums[chosen])} items; {done} already in "{UPLOADED_ALBUM}", {len(todo)} to export.' if done else f'"{chosen}" has {len(albums[chosen])} items to export.')
    if not todo:
        print("Nothing to export.")
        return 0

    destination = args.to / folder_name(chosen)
    print(f"Exporting to {destination}")
    code = export(todo, destination, names, {"label": chosen, "uuid": album_ids.get(chosen)})
    if code:
        print("The export reported a problem. Check the messages above.")
        return code
    print()
    print(f"Done. Drag the files from {destination} into the app.")
    subprocess.run(["open", str(destination)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
