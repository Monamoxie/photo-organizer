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
    # Folder levels under the places folder, broadest first. 2 to 4 of: country, state, county, city.
    "levels": ["country", "city"],
    # Album names. Fields: {year}, one field per level (for example {country}, {city}), and for
    # "other" also {parent}, the name of the folder the album sits in.
    "album_names": {
        "place": "{year} {city}",
        "guess": "{year} Probably {city}",
        "other": "{year} Other {parent}",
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
    "data_folder": "data",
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


# Allowed folder levels, broadest first. A level must come after every broader one.
LEVELS = ["country", "state", "county", "city"]
MIN_LEVELS, MAX_LEVELS = 2, 4


def check(cfg):
    """Stop with a plain message if the settings do not make sense."""
    levels = cfg["levels"]
    if not isinstance(levels, list) or not MIN_LEVELS <= len(levels) <= MAX_LEVELS:
        raise SystemExit(f"config: levels needs {MIN_LEVELS} to {MAX_LEVELS} entries, from {', '.join(LEVELS)}.")
    unknown = [level for level in levels if level not in LEVELS]
    if unknown:
        raise SystemExit(f"config: unknown level {unknown[0]!r}. Use: {', '.join(LEVELS)}.")
    if len(set(levels)) != len(levels):
        raise SystemExit("config: a level can only be used once.")
    ranks = [LEVELS.index(level) for level in levels]
    if ranks != sorted(ranks):
        raise SystemExit(
            f"config: levels must go from broad to narrow ({' > '.join(LEVELS)}), "
            f"but got {' > '.join(levels)}."
        )
    fields = {level: "x" for level in levels}
    for key, template in cfg["album_names"].items():
        extra = {"parent": "x"} if key == "other" else {}
        try:
            template.format(year=2000, **fields, **extra)
        except (KeyError, IndexError, ValueError) as error:
            available = ", ".join("{" + name + "}" for name in ["year", *levels, *extra])
            raise SystemExit(f"config: album_names.{key} is not usable ({error!r}). Available: {available}.")
    return cfg


def load():
    path = config_path()
    cfg = copy.deepcopy(DEFAULTS)
    if path.is_file():
        try:
            cfg = merge(DEFAULTS, json.loads(path.read_text(encoding="utf-8")))
        except ValueError as error:
            raise SystemExit(f"{path} is not valid JSON: {error}")
    return check(cfg)


def data_folder():
    """Where this tool keeps its own files (inside the project unless set otherwise)."""
    env = os.environ.get("PHOTO_ORGANIZER_DATA")
    folder = pathlib.Path(env or load()["data_folder"]).expanduser()
    return folder if folder.is_absolute() else PROJECT / folder
