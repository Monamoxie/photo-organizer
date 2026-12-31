"""The tick put in front of an album's name once you have finished with it."""

from photo_organizer import config

MARK = config.load()["done_mark"]


def is_marked(name):
    return name.lstrip().startswith(MARK)


def strip_mark(label):
    """Remove the tick from the album's own name, leaving its folders alone.

    "Places/Germany/\u2705 2025 Hamburg" -> "Places/Germany/2025 Hamburg"
    """
    head, sep, tail = label.rpartition("/")
    tail = tail.strip()
    if tail.startswith(MARK):
        tail = tail[len(MARK):].strip()
    return head + sep + tail


def marked(name):
    """The name with the tick in front, unless it already has one."""
    name = name.strip()
    return name if is_marked(name) else f"{MARK} {name}"
