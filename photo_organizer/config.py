"""Settings. Defaults live here; a config.json overrides any of them.

The file is looked for in this order: the path in $PHOTO_ORGANIZER_CONFIG,
then config.json in the project folder. Missing keys keep their defaults.
"""

import copy
import json
import os
import pathlib

PROJECT = pathlib.Path(__file__).resolve().parent.parent

DEFAULTS = {
    # Top-level folders created in Photos.
    "folders": {
        "places": "Places",
        "no_location": "No location",
        "screenshots": "Screenshots",
        "unknown_place": "Unknown place",
    },
    # Album names. Fields: {year} {city} {country}.
    "album_names": {
        "city": "{year} {city}",
        "guess": "{year} Probably {city}",
        "other": "{year} Other {country}",
        "unknown_place": "{year} Unknown place",
        "no_location": "{year} No location",
        "screenshots": "{year} Screenshots",
    },
    "min_items_per_city": 5,
    "guess_within_hours": 3,
    # Albums you use as helpers.
    "helper_albums": {"uploaded": "Uploaded", "to_delete": "To delete"},
    "done_mark": "\u2705",
    "export_folder": "~/Desktop/To upload",
    # Where the preview, remembered albums and review choices are kept.
    "data_folder": "~/.photo-organizer",
    "review": {"seconds": 30, "similar": 16},
    # Status written next to new albums in the rows copied for a spreadsheet.
    "sheet_status": "To do",
}


def merge(base, extra):
    out = copy.deepcopy(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        else:
            out[key] = value
    return out


def config_path():
    env = os.environ.get("PHOTO_ORGANIZER_CONFIG")
    return pathlib.Path(env).expanduser() if env else PROJECT / "config.json"


def load():
    path = config_path()
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    try:
        return merge(DEFAULTS, json.loads(path.read_text(encoding="utf-8")))
    except ValueError as error:
        raise SystemExit(f"{path} is not valid JSON: {error}")


def data_folder():
    """Where this tool keeps its own files. Created by whoever writes into it."""
    env = os.environ.get("PHOTO_ORGANIZER_DATA")
    return pathlib.Path(env or load()["data_folder"]).expanduser()
