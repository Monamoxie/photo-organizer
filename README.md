<p align="center">
  <img src="assets/logo.svg" alt="Photo Organizer logo" width="120">
</p>

<h1 align="center">Photo Organizer</h1>

<p align="center">
  Sorts your large Apple Photos library into albums by place and year. It can suggest the best of your near-similar shots, helps you highlight the bad shots, helps you delete them, if approved, and can audit your albums without losing track.
</p>

<p align="center">
  <a href="https://github.com/Monamoxie/photo-organizer/actions/workflows/tests.yml"><img src="https://github.com/Monamoxie/photo-organizer/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/platform-macOS-lightgrey" alt="macOS">
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-green" alt="MIT licence"></a>
</p>

## Why this exists

I had years of photos in iCloud and wanted to move them into my own storage, a trip at a time. Doing that by hand meant scrolling through tens of thousands of photos with no structure, and the same few problems kept coming up:

1. **Nothing was grouped.** Photos shows a timeline. I wanted one album per place and year, such as "2024 Munich", and a folder tree to find them in.
2. **Dragging photos out of the Photos app hands you small previews, not your originals.** I needed a way to export the real files for one album at a time.
3. **Once an album was uploaded, I had to know what to delete from iCloud.** I'd remove the shots I didn't want to keep from the exported folder, and the rest needed to be checked against what I'd exported.
4. **Every album was full of near-duplicates.** Ten shots of the same view, taken seconds apart. Choosing between them by hand takes hours.
5. **I lost track of which albums were done.** Photos has no colour labels or status.

Each problem became a command. They share one config and one way of working: they read your library, show you what they found, and change nothing in Photos until you say yes.

## The four commands

| Command | What it does | Changes Photos? |
|---|---|---|
| `organise` | Creates folders and albums by country, city and year, and files your photos into them. | Adds albums. Never deletes or edits photos. |
| `export` | Copies one album's original files to a folder, ready to upload. | No |
| `review` | Finds groups of similar shots in an album and lets you choose which to keep, side by side in your browser. | Only if you press Finish and confirm in Photos |
| `audit` | After you've uploaded, compares the exported folder with what you kept, then offers to delete the rest from Photos. | Only if you answer yes and confirm in Photos |

A typical album goes through them in this order:

```
organise  →  review  →  export  →  (upload somewhere)  →  audit
 sort into    drop the    originals    your own            delete what you
 albums       near-dupes  to a folder  storage             didn't keep, tick
                                                           the album as done
```

Everything is optional. Use only `review` if that's all you need.

### organise

Reads the library and proposes this structure:

```
Places/
  Germany/
    Munich/
      2024 Munich
      2024 Probably Munich
    2024 Other Germany
  Unknown place/
    2024 Unknown place
No location/
  2024 No location
Screenshots/
  2024 Screenshots
```

| Album | What goes in it |
|---|---|
| `2024 Munich` | Photos and videos located in that city that year |
| `2024 Probably Munich` | No location, but taken within 3 hours of a photo from that city. A guess |
| `2024 Other Germany` | Places with fewer than 5 items that year |
| `2024 Unknown place` | Has a location, but Photos has no country name for it |
| `2024 No location` | No location and nothing nearby in time to guess from |
| `2024 Screenshots` | Screenshots |

It writes the proposal to a text file and opens it. Nothing has changed yet. You then type one album name to create just that album, or `all`. Photos asks you to confirm.

Running it again later only sorts photos that aren't in one of these folders yet. Hidden photos, Recently Deleted and shared albums are ignored. To undo everything, delete the `Places`, `No location` and `Screenshots` folders in Photos. Your photos stay in the library.

It also prints albums that are new since the last run, as rows copied to your clipboard (`album`, `status`, `items`), so you can keep a progress spreadsheet. This is optional.

### export

Exports one album's untouched originals (not edited versions) to `~/Desktop/To upload/<album name>/` and opens the folder. Originals that only live in iCloud are downloaded first, so a big album can take a while.

If you keep an album called **Uploaded** and add photos to it yourself, they are skipped on later exports.

### review

Groups photos from one album that were taken within 30 seconds of each other and look alike. It opens a page in your browser showing one group at a time. The photo Photos scores highest is marked "suggested" and set to keep. Click a photo to flip it between keep and drop.

- Keys: `←` `→` move between groups, `1`–`9` flip a photo, `K` keeps the whole group.
- Your choices are saved as you go, so you can stop and resume.
- Nothing happens in Photos until you press **Finish**. It then offers to delete the dropped photos (Photos asks you to confirm), or gather them in a "To delete" album.
- Videos are left out. Photos with no look-alike are left alone and not shown.

How it decides what looks alike: each photo is shrunk to a 9×9 greyscale picture with the Mac's built-in `sips`, turned into a 64-bit fingerprint of how brightness changes across it (a difference hash), and two photos count as alike when fewer than 16 of those bits differ. The ranking uses the quality score Photos already computed. It cannot tell a better smile from a worse one, so it suggests and you decide.

The page is served only on your own Mac (`127.0.0.1`) and stops when you finish. No photo leaves your computer.

### audit

Run it after you've uploaded an exported album and deleted from the exported folder the photos you don't want to keep.

1. It compares the folder with the list saved at export time.
2. Files still in the folder are kept and left alone.
3. Files missing from the folder are listed. It skips any you've already deleted in Photos, then asks whether to delete the rest. Photos shows its own confirmation, and the photos stay in Recently Deleted for 30 days. If direct deletion isn't allowed, it puts them in a "To delete" album instead.
4. It asks whether to mark the album as finished by putting ✅ in front of its name (`✅ 2024 Munich`), so you can see in the sidebar which albums are done. The tick goes in front because the sidebar cuts long names off at the end.

If the folder has no kept files left, it does nothing, because that looks the same as deleting every photo.

## What it needs

This only works on a Mac, with the Photos app and a Photos library on that Mac. It also needs these installed:

| Needed | What for | How you get it |
|---|---|---|
| [osxphotos](https://github.com/RhetTbull/osxphotos) | Reads your library and exports originals. Everything depends on it | `setup` installs it |
| [uv](https://docs.astral.sh/uv/) | Installs osxphotos and the Python it runs on | `setup` installs it |
| Full Disk Access for Terminal | Lets Terminal read the Photos library | You switch it on; `setup` opens the page |
| `sips` | Makes the tiny pictures `review` compares | Built into macOS |

osxphotos brings its own helpers, `photoscript` and Apple's Photos framework bindings, so you don't install those yourself. You never run osxphotos directly. The commands call it for you.

Run from a plain Python without these, the tool does not start. It tells you what is missing and how to fix it.

## Install

```sh
git clone https://github.com/Monamoxie/photo-organizer.git
cd photo-organizer
python3 -m photo_organizer setup
```

You can also double-click `commands/Setup.command`.

`setup` installs uv and osxphotos if they are missing, asking before each step, then opens the Full Disk Access page and checks the result. The one thing it can't do for you is switch Terminal on there. Before you start, open Photos, go to **Settings → iCloud**, and let iCloud Photos finish syncing. "Optimise Mac Storage" is fine.

To check at any time that everything is in place:

```sh
python3 -m photo_organizer doctor
```

If you'd rather install by hand: `curl -LsSf https://astral.sh/uv/install.sh | sh`, then `uv tool install --python 3.13 osxphotos`, then turn on Full Disk Access for Terminal.

## Run it

Either double-click a file in the `commands/` folder, or run from Terminal. Use the Python that osxphotos installed, because that is the one that has what the tool needs:

```sh
~/.local/share/uv/tools/osxphotos/bin/python -m photo_organizer --help
~/.local/share/uv/tools/osxphotos/bin/python -m photo_organizer review "2024 Munich"
```

If you installed osxphotos somewhere else, set `PHOTO_ORGANIZER_PYTHON` to that Python before double-clicking.

The first time, macOS may ask to let Terminal control Photos, and to give Terminal access to Photos. Allow both.

## Configure it

Everything is set in [`config.json`](config.json), which ships with the settings I use. Edit it to change what you like. Anything you delete from it falls back to the same default.

| Setting | Default | Meaning |
|---|---|---|
| `folders` | `Places`, `No location`, `Screenshots`, `Unknown place` | Names of the top-level folders |
| `levels` | `["country", "city"]` | Folder levels under `Places`, broadest first. 2 to 4 of `country`, `state`, `county`, `city` |
| `album_names` | `{year} {city}` and so on | Album name templates. Fields: `{year}`, one per level (such as `{country}`), and `{parent}` for the "other" album |
| `min_items_per_city` | `5` | Items a city needs in a year to get its own album |
| `guess_within_hours` | `3` | How close in time a photo must be to a located one to guess its place |
| `helper_albums` | `Uploaded`, `To delete` | Names of the helper albums |
| `done_mark` | `✅` | What `audit` puts in front of a finished album |
| `export_folder` | `~/Desktop/To upload` | Where `export` writes |
| `data_folder` | `data` | Where the tool keeps what it writes (preview, remembered albums, review choices). The folder is in the repo, its contents are ignored by git |
| `review.seconds` | `30` | Photos further apart than this are never grouped |
| `review.similar` | `16` | How alike pictures must look, out of 64. Higher groups more loosely |
| `sheet_status` | `To do` | Status written next to new albums in the clipboard rows |

For example, to name albums `Munich 2024` instead of `2024 Munich`, set `"album_names": {"place": "{city} {year}"}`.

Command-line options override the file for one run: `organise --min 10 --hours 1`, `review --seconds 60 --similar 20`.

### Choosing the folder levels

`levels` decides how deep the folders go. With `["country", "state", "city"]` you get `Places/Germany/Bavaria/Munich/2024 Munich`. The order must run from broad to narrow (country, state, county, city), and you can use two to four levels. The tool refuses to start, with a message saying why, if the order is wrong (`["city", "country"]`), a level is repeated or unknown, or an album name template uses a field that isn't one of your levels.

If a photo has no value at a level (say, no state), it goes into an "Other" album in the deepest folder it does have. A city with fewer than `min_items_per_city` photos in a year does the same.

## Safety

- Nothing is deleted or renamed without a clear yes from you, and deleting always goes through Photos' own confirmation.
- Deleted photos stay in Recently Deleted for 30 days. They still count against your iCloud storage until you empty it.
- With iCloud Photos on, a deletion on your Mac syncs to your other devices. That's what you want when you've already uploaded the originals, but check first.
- `export` and `review` read your library and write nothing to it.
- Everything runs locally. No photo, name or location is sent anywhere.

## Limits

- macOS only, and only the Apple Photos library. It relies on osxphotos, which reads Photos' database, so a major macOS update can break it until osxphotos catches up (`uv tool upgrade osxphotos`).
- Similar-shot detection is a plain image fingerprint. It groups by how the picture looks, not by what's in it.
- Parts that talk to Photos (reading, exporting, deleting, renaming) can't be tested automatically. They were tried by hand on macOS 27.

## Problems

| What you see | What to try |
|---|---|
| `This command cannot run yet. Missing: ...` | Do what it says, or run `python3 -m photo_organizer setup` |
| `Operation not permitted`, or it can't read the library | Give Terminal Full Disk Access, then reopen Terminal |
| An error after a macOS update | Run `uv tool upgrade osxphotos` |
| "Apple could not verify" when double-clicking | Happens with downloaded ZIPs. Use `git clone` instead |
| `Photos did not give permission` | System Settings → Privacy & Security → Photos → allow Terminal |

## Roadmap

- More folder levels, such as event or any tag Photos exposes (country, state, county and city work today).
- Other photo sources, such as an Android or Google Photos export.
- A better "alike" check for burst shots, and a choice of how to rank them.

## Development

```sh
python3 -m unittest discover -s tests -t .
```

The tests use made-up data and don't need Photos or osxphotos. CI runs them on Python 3.10, 3.12 and 3.13.

```
photo_organizer/
  __main__.py    command line entry point
  config.py      defaults and config.json
  organize.py    sorting rules and the Photos steps
  export.py      export one album's originals
  audit.py       compare the exported folder, delete, tick
  review.py      similar-shot grouping and the review page
  preflight.py   requirement checks, doctor and setup
  new_albums.py  new albums as rows for a spreadsheet
  marks.py       the finished tick
commands/        double-clickable wrappers
tests/
```

`export` writes small hidden files into the export folder (`.exported-files.json`, `.exported-uuids.txt`, `.exported-album.json`, `.export-report.json`). `audit` reads them to know what was exported. See [CONTRIBUTING.md](CONTRIBUTING.md) if you want to help.

## Licence

[MIT](LICENSE)
