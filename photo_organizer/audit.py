"""Compare an exported album folder with what was exported, then tidy up Photos.

Run it after uploading. Files still in the folder are the ones you kept. Files missing
from it are the ones you decided not to keep.

The removed photos can be deleted from Photos once you confirm in Photos itself. If
deleting directly is not allowed, they go into a "To delete" album instead; open it,
press Cmd+A, then Cmd+Delete.

Nothing is deleted unless you answer yes. Photos keeps deleted items in Recently
Deleted for 30 days.
"""

import argparse
import json
import pathlib
import re
import sys
from collections import defaultdict

from photo_organizer import config
from photo_organizer.export import ALBUM_FILE, DEFAULT_ROOT, FILES_FILE, REPORT_FILE
from photo_organizer.marks import MARK, is_marked, marked

DELETE_ALBUM = config.load()["helper_albums"]["to_delete"]
COPY_SUFFIX = re.compile(r" \(\d+\)(?=\.[^.]*$|$)")


def normal(name):
    """A file name as compared: lowercase, without a " (1)" copy marker."""
    return COPY_SUFFIX.sub("", name or "").casefold()


def audit(expected, files):
    """Split the exported photos into (kept, gone, unsure) lists of uuids.

    expected is {uuid: file name it was exported as}; files are the names now in the folder.
    Photos that share a file name can only be told apart when all or none of them are left.
    If only some are left they are "unsure" and are not touched.
    """
    present = defaultdict(int)
    for name in files:
        present[normal(name)] += 1
    groups = defaultdict(list)
    for uuid, name in expected.items():
        groups[normal(name)].append(uuid)
    kept, gone, unsure = [], [], []
    for name, uuids in groups.items():
        have = present[name]
        if have >= len(uuids):
            kept += uuids
        elif have == 0 and name:
            gone += uuids
        else:
            unsure += uuids
    return kept, gone, unsure


def from_report(report):
    """{uuid: file name} for what the export report says was exported."""
    out = {}
    for row in report:
        if row.get("uuid") and row.get("filename") and not row.get("error") and (row.get("exported") or row.get("skipped")):
            out[row["uuid"]] = pathlib.Path(row["filename"]).name
    return out


def read_expected(folder):
    """What was exported into a folder, from the export report or else the saved file list."""
    report = folder / REPORT_FILE
    if report.is_file():
        found = from_report(json.loads(report.read_text(encoding="utf-8")))
        if found:
            return found
    saved = folder / FILES_FILE
    return json.loads(saved.read_text(encoding="utf-8")) if saved.is_file() else {}


def exported_folders(root):
    if not root.is_dir():
        return []
    return sorted(p for p in root.iterdir() if p.is_dir() and read_expected(p))


def ask(question):
    return input(f"{question} (yes/no) > ").strip().casefold() in ("y", "yes")


def add_to(album_name, uuids):
    import photoscript

    from photo_organizer.organize import add_to_album

    library = photoscript.PhotosLibrary()
    album = library.album(album_name, top_level=True) or library.create_album(album_name)
    return add_to_album(album, uuids)


def find_assets(uuids):
    """Look up which of these photos still exist in Photos.

    Returns ({uuid: asset}, problem). Photos already deleted, including ones in Recently
    Deleted, are not found. problem is a message if Photos would not let us look.
    """
    import threading

    import Photos

    try:
        done = threading.Event()
        result = {}

        def answered(status):
            result["status"] = status
            done.set()

        Photos.PHPhotoLibrary.requestAuthorizationForAccessLevel_handler_(Photos.PHAccessLevelReadWrite, answered)
        done.wait(120)
        if result.get("status") != Photos.PHAuthorizationStatusAuthorized:
            return {}, "Photos did not give permission. In System Settings > Privacy & Security > Photos, allow Terminal."
        suffix = "/L0/001"
        found = Photos.PHAsset.fetchAssetsWithLocalIdentifiers_options_([u + suffix for u in uuids], None)
        assets = {}
        for i in range(found.count()):
            asset = found.objectAtIndex_(i)
            assets[str(asset.localIdentifier()).removesuffix(suffix)] = asset
        return assets, None
    except Exception as e:
        return {}, f"Could not look in Photos ({e})."


def delete_from_photos(uuids):
    """Delete photos from the library. Photos asks for confirmation first, and keeps them in
    Recently Deleted for 30 days. Returns an error message, or None on success."""
    import Photos

    assets, problem = find_assets(uuids)
    if problem:
        return problem
    if not assets:
        return "Photos could not find those photos."
    try:
        chosen = list(assets.values())
        ok, error = Photos.PHPhotoLibrary.sharedPhotoLibrary().performChangesAndWait_error_(
            lambda: Photos.PHAssetChangeRequest.deleteAssets_(chosen), None
        )
        if not ok:
            return f"Nothing was deleted ({error})."
        print(f"Deleted {len(chosen)} photos. They stay in Recently Deleted for 30 days.")
        return None
    except Exception as e:  # the caller falls back to the album
        return f"Could not delete directly ({e})."


def mark_done(folder):
    """Put a tick in front of the album's name in Photos and return a message."""
    import photoscript

    library = photoscript.PhotosLibrary()
    saved = folder / ALBUM_FILE
    info = json.loads(saved.read_text(encoding="utf-8")) if saved.is_file() else {}
    album = None
    try:
        if info.get("uuid"):
            album = library.album(uuid=info["uuid"])
        if album is None:  # an older export: find it by name
            wanted = (info.get("label") or folder.name).rsplit("/", 1)[-1]
            matches = [a for a in library.albums() if a.name.strip() in (wanted, MARK + " " + wanted)]
            album = matches[0] if len(matches) == 1 else None
    except Exception as e:
        return f"Could not find the album in Photos ({e})."
    if album is None:
        return "Could not tell which album that is, so its name was not changed."
    if is_marked(album.name):
        return f'"{album.name}" already has the tick.'
    album.name = marked(album.name)
    return f'Renamed to "{album.name}".'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", help="the exported album's folder name; asked for if left out")
    parser.add_argument("--root", type=pathlib.Path, default=DEFAULT_ROOT, help="where the exports are")
    args = parser.parse_args()

    folders = exported_folders(args.root)
    if not folders:
        print(f"No exported albums found in {args.root}. Run Export Album first.")
        return 1
    chosen = None
    wanted = (args.folder or "").strip().casefold()
    if wanted:
        found = [f for f in folders if wanted in f.name.casefold()]
        exact = [f for f in found if f.name.casefold() == wanted]
        found = exact or found
        chosen = found[0] if len(found) == 1 else None
    while chosen is None:
        print("Exported albums:")
        for f in folders:
            print(f"    {f.name}")
        answer = input("Which one? Type its name, or press Return to quit\n> ").strip().casefold()
        if not answer:
            return 0
        found = [f for f in folders if answer in f.name.casefold()]
        exact = [f for f in found if f.name.casefold() == answer]
        found = exact or found
        if len(found) == 1:
            chosen = found[0]
        else:
            print("No match." if not found else "More than one matches. Type more of the name.")

    expected = read_expected(chosen)
    files = [p.name for p in chosen.iterdir() if p.is_file() and not p.name.startswith(".")]
    kept, gone, unsure = audit(expected, files)
    print()
    print(f'"{chosen.name}": {len(expected)} were exported.')
    print(f"  {len(kept)} are still in the folder (kept)")
    print(f"  {len(gone)} are no longer in the folder (removed by you)")
    if unsure:
        print(f"  {len(unsure)} share a file name with another photo and cannot be told apart. They are left alone.")
    if not kept:
        print()
        print("The folder has none of the exported files left. If you deleted the folder after")
        print("uploading, that looks the same as deleting every photo, so nothing is done.")
        return 1
    for uuid in gone[:60]:
        print(f"      removed: {expected[uuid]}")
    if len(gone) > 60:
        print(f"      ... and {len(gone) - 60} more")

    print()
    print(f"The {len(kept)} files still in the folder are left alone in Photos.")
    if gone:
        present, problem = find_assets(gone)
        if problem:
            print(problem)  # cannot tell, so assume they are all still there
        else:
            already = [u for u in gone if u not in present]
            if already:
                print(f"{len(already)} of the {len(gone)} removed photos are already deleted from Photos (nothing to do for those).")
            gone = [u for u in gone if u in present]
    if not gone:
        print("Nothing is left to delete.")
    else:
        deleted = False
        if ask(f"Delete the {len(gone)} removed photos from Photos now? Photos will ask you to confirm"):
            problem = delete_from_photos(gone)
            deleted = problem is None
            if problem:
                print(problem)
        if not deleted and ask(f'Put the {len(gone)} removed photos in an album called "{DELETE_ALBUM}" instead?'):
            failed = add_to(DELETE_ALBUM, gone)
            print(f'Done. {failed} could not be found in Photos.')
            print(f'In Photos open "{DELETE_ALBUM}", press Cmd+A, then Cmd+Delete to delete them.')
            print("(Plain Delete only removes them from the album.) They stay in Recently Deleted for 30 days.")

    print()
    if ask(f"Mark this album as finished by putting {MARK} in front of its name in Photos?"):
        print(mark_done(chosen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
