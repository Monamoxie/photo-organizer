<p align="center">
  <img src="assets/logo.svg" alt="Photo Organizer logo" width="120">
</p>

<h1 align="center">Photo Organizer</h1>

<p align="center">
  Sorts your massive Apple Photos library into albums by location and year. Suggests the best of your near-duplicates, helps you to identify the bad ones and delete them (only if you wish), and does a full audit of your albums
</p>

<p align="center">
  <a href="https://github.com/Monamoxie/photo-organizer/actions/workflows/tests.yml"><img src="https://github.com/Monamoxie/photo-organizer/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/platform-macOS-lightgrey" alt="macOS">
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-green" alt="MIT licence"></a>
</p>

## Why this exists

I had many thousands of photos on my iPhone and in iCloud, taken close to 10 years now. I wanted to go through them to decide which were worth keeping, and get rid of the rest to free up space.

Manually doing this would involve looking at each and every one of the photos in no particular order, and I ran into the same issues again and again:

1. **Nothing was grouped.** Photos from trips always end up needing some kind of organization. I wanted albums to be dynamically organized on their own based on location and the year. Something like '2024 Munich' inside a folder setup. That is what the `organise` command tries to handle.
2. **Dragging photos out of the Photos app only gives you small previews, not the originals.** Dragging things out of the Photos app never gives you the full files though. Only previews were handed so I needed a separate step to get the originals. The `export` copies an album into a folder on the computer. 
3. **Every album was full of near-duplicates.** As you may already know, that's typical of travel photos. You end up with ten or more shots of the same view, captured seconds apart and choosing which one to keep can take hours. So `review` groups the look-alikes, shows them side by side and suggests the best one.
4. **Once I uploaded an album, I had to work out what to delete from iCloud.** Once you've decided what to keep and what to drop, you still have to carry those decisions back to your iCloud library. So `audit` compares the folder with what you exported and deletes the difference, after you confirm in Photos. It also puts a checkmark ✅ on the album, so you can see which ones you've already cleaned up.

## The four commands

| Command | What it does | Changes Photos? |
|---|---|---|
| `organise` | Creates folders and albums by country, city and year, and moves your photos into them. | No. It only creates albums and moves photos into them. It never deletes or edits a photo. |
| `export` | Copies the original files of one album to a folder on your laptop, ready to inspect, upload or analyse. | No |
| `review` | Finds groups of similar shots in an album and lets you pick which to keep, side by side in your browser. | Yes, but only when you press Finish and confirm in Photos |
| `audit` | Compares the exported folder with what you kept, then offers to delete the difference from Photos. | Yes, but only when you answer yes and confirm in Photos |

A typical album goes through them in this order:

```
organise  →  review  →  export  →  (upload somewhere)  →  audit
 sort into    drop the    originals    your own            delete what you
 albums       near-dupes  to a folder  storage             didn't keep, tick
                                                           the album as done
```

Every step is optional. Use only `review` if that's all you need.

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

It writes the proposal to a text file and opens it. Type an album name to create or just all if you want everything done. Confirm to proceed.

Future runs will sort photos that are not already in one of these folders. Hidden photos, recently deleted or shared albums are automatically ignored. 

New albums will also get copied to the clipboard as rows with album status and items. It is handy for pasting in a spreadsheet if you wish to track your album names. 

### export

Exports one album's untouched originals (no edits) to `~/Desktop/To upload/<album name>/`. Originals that only live in iCloud are downloaded first, so big albums take a while.

Photos you add to an album called **Uploaded** are skipped on later exports.

### review

Groups photos from one album that were taken within 30 seconds of each other and look alike, then shows one group at a time in your browser. The photo Photos scores highest is marked "suggested" and kept by default. Click a photo to flip it between keep and drop.

- `←` `→` move between groups, `1`–`9` flip a photo, `K` keeps the whole group
- Choices are saved as you go
- Photos stays untouched until **Finish**, which deletes the dropped photos (Photos confirms) or moves them to a "To delete" album
- Videos and photos with no look-alike are skipped

"Alike" means a 64-bit difference hash of a 9×9 greyscale copy (made with `sips`), with fewer than 16 bits differing. Ranking uses the quality score Photos already has. Expect it to miss things like a better smile. It suggests, you decide.

The page is served on `127.0.0.1` only and stops when you finish.

### audit

Run it after you've uploaded an exported album and deleted the rejects from the folder.

1. Compares the folder with the list saved at export time.
2. Leaves the files still in the folder alone.
3. Lists the missing files, skips any already deleted in Photos, and asks before deleting the rest. Photos confirms, and the photos stay in Recently Deleted for 30 days. If direct deletion isn't allowed, they go to a "To delete" album.
4. Offers to mark the album done by prefixing ✅ (`✅ 2024 Munich`). A prefix, because the sidebar truncates long names at the end.

If the folder has no kept files left, it does nothing. That looks the same as "delete everything".

## What it needs

A Mac with Photos and a Photos library, plus:

| Needed | What for | How you get it |
|---|---|---|
| [osxphotos](https://github.com/RhetTbull/osxphotos) | Reads the library, exports originals | `setup` installs it |
| [uv](https://docs.astral.sh/uv/) | Installs osxphotos and its Python | `setup` installs it |
| Full Disk Access for Terminal | Lets Terminal read the library | You switch it on; `setup` opens the page |
| `sips` | Makes the small images `review` compares | Built into macOS |

`photoscript` and the Photos framework bindings come with osxphotos. If anything is missing, the tool won't start and tells you what to fix.

## Install

```sh
git clone https://github.com/Monamoxie/photo-organizer.git
cd photo-organizer
python3 -m photo_organizer setup
```

Or double-click `commands/Setup.command`.

`setup` asks before installing uv and osxphotos, then opens the Full Disk Access page. Switching Terminal on there is the one manual step. Before you start, let iCloud Photos finish syncing (Photos → Settings → iCloud). "Optimise Mac Storage" is fine.

Check the setup any time:

```sh
python3 -m photo_organizer doctor
```

Manual install: `curl -LsSf https://astral.sh/uv/install.sh | sh`, then `uv tool install --python 3.13 osxphotos`, then Full Disk Access for Terminal.

## Run it

Double-click a file in `commands/`, or:

```sh
python3 -m photo_organizer --help
python3 -m photo_organizer review "2024 Munich"
```

The tool switches to the Python that osxphotos installed. If yours lives elsewhere, set `PHOTO_ORGANIZER_PYTHON`. On first run, macOS asks to let Terminal control Photos and access it. Allow both.

## Configure it

Edit [`config.json`](config.json). It ships with my settings, and anything you delete falls back to the default.

| Setting | Default | Meaning |
|---|---|---|
| `folders` | `Places`, `No location`, `Screenshots`, `Unknown place` | Top-level folder names |
| `levels` | `["country", "city"]` | Folder levels under `Places`, broadest first. 2 to 4 of `country`, `state`, `county`, `city` |
| `album_names` | `{year} {city}` and so on | Album name templates. Fields: `{year}`, one per level (such as `{country}`), and `{parent}` for the "other" album |
| `min_items_per_city` | `5` | Items a city needs in a year to get its own album |
| `guess_within_hours` | `3` | Max time gap to a located photo when guessing a place |
| `helper_albums` | `Uploaded`, `To delete` | Helper album names |
| `done_mark` | `✅` | Prefix `audit` adds to a finished album |
| `export_folder` | `~/Desktop/To upload` | Where `export` writes |
| `data_folder` | `data` | Where the tool keeps its files (preview, remembered albums, review choices). The folder is in the repo, its contents are git-ignored |
| `review.seconds` | `30` | Photos further apart than this are never grouped |
| `review.similar` | `16` | Max differing bits, out of 64. Higher groups more loosely |
| `sheet_status` | `To do` | Status written next to new albums in the clipboard rows |

Example: `"album_names": {"place": "{city} {year}"}` gives `Munich 2024`.

Command-line options override the file for one run: `organise --min 10 --hours 1`, `review --seconds 60 --similar 20`.

### Choosing the folder levels

`levels` runs broad to narrow, 2 to 4 of `country`, `state`, `county`, `city`. `["country", "state", "city"]` gives `Places/Germany/Bavaria/Munich/2024 Munich`.

The tool refuses to start, with a message, if the order is wrong (`["city", "country"]`), a level repeats or doesn't exist, or a name template uses a field outside your levels.

A photo with no value at a level goes into an "Other" album in the deepest folder it has. Cities under `min_items_per_city` do the same.

## Safety

- Nothing is deleted or renamed without your yes, and every deletion goes through Photos' own confirmation
- Deleted photos stay in Recently Deleted for 30 days and still count against your iCloud storage until you empty it
- With iCloud Photos on, deletions sync to your other devices. Check before you run `audit`
- `export` and `review` only read the library
- Everything runs locally. Nothing is sent anywhere

## Limits

- macOS and Apple Photos only. osxphotos reads Photos' database, so a major macOS update can break things until osxphotos catches up (`uv tool upgrade osxphotos`)
- Similar-shot detection compares how pictures look, not what's in them
- The parts that talk to Photos (read, export, delete, rename) have no automated tests. I tried them by hand on macOS 27

## Problems

| What you see | What to try |
|---|---|
| `This command cannot run yet. Missing: ...` | Do what it says, or run `python3 -m photo_organizer setup` |
| `Operation not permitted`, or it can't read the library | Give Terminal Full Disk Access, then reopen Terminal |
| An error after a macOS update | `uv tool upgrade osxphotos` |
| "Apple could not verify" when double-clicking | Happens with downloaded ZIPs. Use `git clone` |
| `Photos did not give permission` | System Settings → Privacy & Security → Photos → allow Terminal |

## Roadmap

- More folder levels, such as event or any tag Photos exposes
- Other photo sources, such as an Android or Google Photos export
- A better "alike" check for burst shots, and a choice of how to rank them

## Development

```sh
python3 -m unittest discover -s tests -t .
```

Tests use made-up data and need neither Photos nor osxphotos. CI runs them on Python 3.10, 3.12 and 3.13.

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

`export` writes hidden files into the export folder (`.exported-files.json`, `.exported-uuids.txt`, `.exported-album.json`, `.export-report.json`). `audit` reads them. See [CONTRIBUTING.md](CONTRIBUTING.md) to help out.

## Licence

[MIT](LICENSE)
