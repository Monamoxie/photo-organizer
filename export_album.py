"""Export one album's original photos and videos to a folder, ready to upload.

Photos in the album that are already in the album "In the app" are left out, so
running it again later only brings what is new. Nothing in Photos is changed.
"""

import argparse
import json
import pathlib
import subprocess
import sys

UPLOADED_ALBUM = "In the app"
DEFAULT_ROOT = pathlib.Path.home() / "Desktop" / "To upload"
# Written next to the exported files, so a later step knows exactly what was exported.
UUIDS_FILE = ".exported-uuids.txt"
# Which file name each exported photo should have, so a later audit can see what is missing.
FILES_FILE = ".exported-files.json"
REPORT_FILE = ".export-report.json"


def label(album):
    """"Places/Germany/Munich/2024 Munich": the folders and the album name."""
    return "/".join(list(album.folder_names) + [album.title or ""])


def find(labels, answer):
    """The album labels an answer names: an exact path or name, else any that contain it."""
    wanted = answer.strip().casefold()
    if not wanted:
        return []
    exact = [name for name in labels if name.casefold() == wanted]
    by_title = [name for name in labels if name.rsplit("/", 1)[-1].casefold() == wanted]
    if exact:
        return exact
    if by_title:
        return by_title
    return [name for name in labels if wanted in name.casefold()]


def not_yet_uploaded(uuids, uploaded):
    """The photos still to upload, in the album's order."""
    return [uuid for uuid in uuids if uuid not in uploaded]


def folder_name(name):
    """A safe folder name from an album label: only its last part, no slashes."""
    last = name.rsplit("/", 1)[-1].strip() or "album"
    return last.replace(":", "-")


def read_albums():
    """Returns ({album label: [uuid]}, {uuid: original file name})."""
    import osxphotos
    from osxphotos.utils import get_system_library_path

    default = pathlib.Path.home() / "Pictures" / "Photos Library.photoslibrary"
    library = get_system_library_path() or str(default)
    print(f"Library: {library}")
    db = osxphotos.PhotosDB(dbfile=library)
    albums = {}
    names = {}
    for album in db.album_info:
        photos = [p for p in album.photos if not (p.hidden or p.intrash or p.shared)]
        albums[label(album)] = [p.uuid for p in photos]
        names.update({p.uuid: p.original_filename for p in photos})
    return albums, names


VIDEO_EXTENSIONS = {".mov", ".mp4", ".m4v"}
WEB_SUFFIX = ".web.mp4"


def web_copy_name(name):
    """"IMG_1.MOV" -> "IMG_1.web.mp4", or None for a file that needs no web copy."""
    path = pathlib.PurePath(name)
    if path.suffix.lower() not in VIDEO_EXTENSIONS or name.lower().endswith(WEB_SUFFIX):
        return None
    return path.stem + WEB_SUFFIX


def make_web_copies(destination):
    """Write a browser-friendly copy (H.264 video, AAC sound) beside each video.

    iPhone videos are HEVC with PCM sound, which Safari plays but Firefox does not. The
    original is not touched. The copy is about the same size as the original or smaller.
    """
    made = 0
    for video in sorted(destination.iterdir()):
        copy = web_copy_name(video.name)
        if not copy or video.name.startswith("."):
            continue
        target = destination / copy
        if target.exists():
            continue
        print(f"Making a web copy of {video.name}...")
        result = subprocess.run(
            ["avconvert", "--source", str(video), "--preset", "Preset1920x1080", "--output", str(target)],
            capture_output=True, text=True,
        )
        if result.returncode or not target.exists():
            print(f"  Could not convert {video.name}: {result.stdout.strip()} {result.stderr.strip()}")
            target.unlink(missing_ok=True)
        else:
            made += 1
    return made


def export(uuids, destination, names):
    destination.mkdir(parents=True, exist_ok=True)
    (destination / UUIDS_FILE).write_text("\n".join(uuids) + "\n", encoding="utf-8")
    (destination / FILES_FILE).write_text(
        json.dumps({uuid: names.get(uuid) for uuid in uuids}, indent=1), encoding="utf-8"
    )
    tool = pathlib.Path(sys.executable).parent / "osxphotos"
    command = [
        str(tool), "export", str(destination),
        "--uuid-from-file", str(destination / UUIDS_FILE),
        "--download-missing",  # originals that only live in iCloud are fetched first
        "--skip-edited",  # the untouched original, not the edited version
        "--skip-live",  # a Live Photo exports as its photo, not also as a short video
        "--filename", "{original_name}",  # the camera's own file name, so an audit can match it
        "--update",  # running it again does not repeat files already exported
        "--report", str(destination / REPORT_FILE),
    ]
    return subprocess.run(command).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("album", nargs="?", help="album name; asked for if left out")
    parser.add_argument("--to", type=pathlib.Path, default=DEFAULT_ROOT, help="folder to export into")
    args = parser.parse_args()

    print("Reading your library. This can take a few minutes...")
    albums, names = read_albums()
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
    print(f'"{chosen}" has {len(albums[chosen])} items; {done} already in "{UPLOADED_ALBUM}", {len(todo)} to export.')
    if not todo:
        print("Nothing to export.")
        return 0

    destination = args.to / folder_name(chosen)
    print(f"Exporting to {destination}")
    code = export(todo, destination, names)
    if code:
        print("The export reported a problem. Check the messages above.")
        return code
    make_web_copies(destination)
    print()
    print(f"Done. Drag the files from {destination} into the app.")
    print("Videos come with a .web.mp4 copy. Drag both together so the site can play it in any browser.")
    subprocess.run(["open", str(destination)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
