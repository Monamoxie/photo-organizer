# Photo organiser

Sorts an Apple Photos library on a Mac into folders and albums by country, city
and year, to make it easier to review a large collection.

It runs on your Mac. It creates folders and albums and adds photos to them. It
never deletes or edits photos, and leaves your own albums as they are.

## What you get

```
Places/
  <Country>/
    <City>/
      2025 <City>
      2025 Probably <City>
    2025 Other <Country>
  Unknown place/
    2025 Unknown place
No location/
  2025 No location
Screenshots/
  2025 Screenshots
```

(`2025` stands for whichever year the photos were taken.)

| Album | What goes in it |
|---|---|
| `2025 <City>` | Photos and videos with a location in that city that year |
| `2025 Probably <City>` | No location, but taken within 3 hours of a photo from that city. It is a guess |
| `2025 Other <Country>` | Places with fewer than 5 items that year |
| `2025 Unknown place` | Has a location, but Photos has no country name for it |
| `2025 No location` | No location and nothing nearby in time to guess from |
| `2025 Screenshots` | Screenshots |

Hidden items, items in Recently Deleted and shared albums are left out.

## Set up on a new Mac

1. Open **Photos**. In **Settings → iCloud**, turn on **iCloud Photos** and wait
   for syncing to finish. "Optimise Mac Storage" is fine.
2. Open the **Terminal** app and install [uv](https://docs.astral.sh/uv/):

   ```sh
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. Close Terminal, open it again, and install
   [osxphotos](https://github.com/RhetTbull/osxphotos):

   ```sh
   uv tool install --python 3.13 osxphotos
   ```

4. In **System Settings → Privacy & Security → Full Disk Access**, turn on
   **Terminal**, then quit and reopen it.
5. Download this project with `git clone`.

## Run it

1. In Finder, double-click **`Organise Photos.command`**.
2. Wait while it reads the library. The list of proposed albums opens in
   TextEdit. Nothing has changed yet.
3. In the Terminal window, choose:
   - type one album name, such as `2025 Screenshots`, to create only that one
   - type `all` to create everything
   - press Return to quit
4. Photos asks you to confirm the changes, about once per album. If macOS asks
   to let Terminal control Photos, allow it.

The list is saved as `photo-preview.txt` in this project folder. It shows where you have
been. Git is set to ignore it, so it is not committed.

## New albums for your sheet

`Organise Photos.command` also prints the albums that are new since you last ran it, as rows
of `Album`, `To do`, `Items`, and copies them to the clipboard. Paste them at the bottom of
your sheet. This includes the albums it is about to create for new photos. Albums already in
your sheet that have gained photos are listed separately, so you can set them back to To do.

- It remembers what it has shown you in `known-albums.json` (not committed). It asks "Have you
  pasted them?" before remembering, so nothing is lost if you stop halfway.
- The first run starts from your last `photo-preview.txt`, so only albums created after that appear.
- Names are compared without stray spaces, because Photos allows a trailing space in an album
  name and the sheet drops it.

## Export an album, ready to upload

Dragging pictures out of the Photos app into a web page hands over small previews,
not your originals. This exports the real files instead.

1. Double-click **`Export Album.command`**.
2. Wait while it reads the library, then type an album name (or part of it).
3. It exports that album's untouched originals into `~/Desktop/To upload/<album name>/`
   and opens the folder. Drag the files from there into the app.
4. When the album is uploaded, delete the exported folder. The files are copies.

- If you keep an album called **Uploaded** and add photos to it yourself, they are left out of
  later exports. Without that album, exporting an album again brings all of it again (the app
  skips a photo that is already in the same book).
- Originals that only live in iCloud are downloaded first, so the first run of a big album
  can take a while. Try a small album first.
- Edited versions are not exported, only the original. A Live Photo exports as its photo.
- Nothing in Photos is changed.

## Audit an album after uploading

Double-click **`Audit Album.command`** once you have uploaded an exported album and removed
from its folder the photos you decided not to keep.

1. It compares the folder with the list saved at export time.
2. Files still in the folder are what you kept. They are left alone in Photos.
3. Files missing from the folder are what you removed. It first checks which of them are still in Photos and skips any you already deleted there. It lists them and asks whether to delete
   them from Photos now. Photos shows its own confirmation, and they stay in Recently Deleted for
   30 days. If direct deletion is not allowed, it offers to put them in an album called
   **To delete** instead: open it in Photos, press Cmd+A, then Cmd+Delete.
   (Plain Delete only removes them from the album.)
4. Last, it asks whether to mark the album as finished. If yes, it puts a green tick in front of the
   album's name in Photos (`✅ 2025 Hamburg`), so you can see in the sidebar which albums are done. The tick goes in front, not at the end, because the sidebar cuts long names off and a tick at the end could be hidden.
   The tick is ignored everywhere else: Export Album still finds the album by its plain name, and the
   new-albums list does not treat it as a new album. To undo it, rename the album by hand. If new photos
   later land in the same place and year, the organiser makes a fresh `2025 Hamburg` album for them,
   so the finished one stays finished.

Nothing is deleted unless you answer yes and confirm in Photos. If the folder is empty it does nothing,
because that looks the same as deleting every photo.

## Review similar shots

Double-click **Review Similar.command**, type an album's name, and wait a few minutes while it reads the album.

It looks for photos taken within two minutes of each other that also look alike, and opens a page in your browser showing one group at a time, side by side. The shot Photos scores highest is marked "suggested" and set to keep; the others are set to drop. Click a photo to flip it between keep (green) and drop (red). Arrow keys move between groups, number keys flip a photo, K keeps the whole group.

Nothing happens in Photos until you press **Finish**. Then it offers to delete the dropped photos (Photos asks you to confirm), or to gather them in an album called "To delete" instead. Your choices are saved as you go, so you can stop and carry on later.

Good to know:
- Videos are left out.
- It cannot tell a better smile from a worse one. It suggests, you decide.
- The page runs only on your Mac and closes when you finish. No photo leaves your computer.
- Options: `--seconds 120` (how far apart in time) and `--similar 16` (how alike; higher groups more loosely).
- Try it on one small album first.

## Run it again later

Just double-click the same file. Anything already in `Places`, `No location` or
`Screenshots` is skipped, so only new items are sorted. They are added to the
existing albums, or to a new album if there isn't one yet.

Things to know:

- **Wait for new photos to reach your Mac** before running, and give Photos time
  to work out their place names.
- **Items are not moved once sorted.** If a city had fewer than 5 items, they stay
  in `Other` even if later photos give that city its own album.
- **Moving something yourself:** add it to the right album, then remove it from
  the old one. Later runs leave it alone.
- **Deleting an album** (not the photos) means the next run sorts them again.

## Options

To change the rules, run it from Terminal in this folder:

```sh
~/.local/share/uv/tools/osxphotos/bin/python organize.py --min 10 --hours 1
```

| Option | Default | Meaning |
|---|---|---|
| `--min` | 5 | Items a city needs in a year to get its own album |
| `--hours` | 3 | How close in time a photo must be to guess a location |

## Undo

Delete the `Places`, `No location` and `Screenshots` folders in Photos. The
photos stay in your library.

## Problems

| What you see | What to try |
|---|---|
| `Operation not permitted`, or it can't read the library | Check Full Disk Access for Terminal, then reopen Terminal |
| `No such file or directory` mentioning `osxphotos` | Do setup steps 2 and 3 |
| An error after a macOS update | Run `uv tool upgrade osxphotos` |
| "Apple could not verify" when double-clicking | This happens with downloaded ZIPs. Use `git clone` instead |

## For developers

- `organize.py` holds the sorting rules and the Photos steps.
- `export_album.py` exports an album's originals. `audit_album.py` compares the export folder with
  what was exported and tidies Photos. `new_albums.py` works out the new-albums list. `marks.py` is
  the finished-tick. Each export writes small hidden files into its folder (`.exported-files.json`,
  `.exported-uuids.txt`, `.exported-album.json`, `.export-report.json`) that the audit reads.
- `review_similar.py` finds similar shots (a tiny 9 x 9 picture made with the Mac's `sips`, a 64 bit fingerprint, grouped when taken close in time) and serves the review page on 127.0.0.1 only. Choices are saved in `review-state/`.
- The `.command` files are the double-click entry points; each just starts the matching script.
- `test_*.py` test the rules on made-up data: `python3 -m unittest`. The steps that talk to Photos
  (export, deleting, renaming) cannot be tested that way and were checked by hand.
- Last used with macOS 27.0.1 and osxphotos 0.78.3.
