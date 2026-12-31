"""Check that what the tool needs is in place, and say how to fix it if not.

Uses only the standard library, so it works before anything has been installed.
"""

import importlib.util
import os
import pathlib
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import Callable

PROJECT = pathlib.Path(__file__).resolve().parent.parent
TOOL_PYTHON = pathlib.Path(
    os.environ.get("PHOTO_ORGANIZER_PYTHON")
    or pathlib.Path.home() / ".local" / "share" / "uv" / "tools" / "osxphotos" / "bin" / "python"
)
SETUP_HINT = "Run: python3 -m photo_organizer setup   (or double-click Setup.command)"
FULL_DISK_ACCESS = "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"

# Commands that read or change a Photos library.
NEEDS_PHOTOS = ("organise", "export", "audit", "review")


@dataclass
class Requirement:
    name: str
    ok: Callable[[], bool]
    fix: str


def has_module(name):
    return importlib.util.find_spec(name) is not None


def library_path():
    """The Photos library this Mac uses, or None."""
    if has_module("osxphotos"):
        try:
            from osxphotos.utils import get_system_library_path

            found = get_system_library_path()
            if found:
                return pathlib.Path(found)
        except Exception:
            pass
    default = pathlib.Path.home() / "Pictures" / "Photos Library.photoslibrary"
    return default if default.exists() else None


def library_readable():
    """True if the library's database can be opened (needs Full Disk Access for Terminal)."""
    library = library_path()
    if library is None:
        return False
    for name in ("Photos.sqlite", "photos.db"):
        database = library / "database" / name
        if database.exists():
            try:
                with open(database, "rb"):
                    return True
            except OSError:
                return False
    return True


def wrong_python_hint():
    """If osxphotos is installed for another Python, say which one to use."""
    if TOOL_PYTHON.exists() and pathlib.Path(sys.executable).resolve() != TOOL_PYTHON.resolve():
        return f"osxphotos is installed for another Python. Run with: {TOOL_PYTHON} -m photo_organizer <command>"
    return SETUP_HINT


def other_python():
    """The osxphotos Python, if this is a different one and it is installed."""
    if os.environ.get("PHOTO_ORGANIZER_REEXEC"):
        return None
    if TOOL_PYTHON.exists() and pathlib.Path(sys.executable).resolve() != TOOL_PYTHON.resolve():
        return TOOL_PYTHON
    return None


def requirements(command):
    hint = wrong_python_hint()
    needs = [
        Requirement("A Mac (macOS)", lambda: platform.system() == "Darwin", "This tool only runs on macOS."),
        Requirement("osxphotos", lambda: has_module("osxphotos"), hint),
        Requirement("photoscript (installed with osxphotos)", lambda: has_module("photoscript"), hint),
        Requirement("Apple's Photos framework (installed with osxphotos)", lambda: has_module("Photos"), hint),
        Requirement(
            "A Photos library on this Mac",
            lambda: library_path() is not None,
            "Open the Photos app once so it creates a library, or point to yours with the Photos app's System Photo Library setting.",
        ),
        Requirement(
            "The app you run this in can read the library (Full Disk Access)",
            library_readable,
            "System Settings > Privacy & Security > Full Disk Access: turn on the app you are typing in "
            "(Terminal, iTerm, VS Code...), then quit and reopen it.",
        ),
    ]
    if command == "review":
        needs.append(Requirement("sips (built into macOS)", lambda: shutil.which("sips") is not None, "sips ships with macOS; this Mac seems to be missing it."))
    return needs


def failures(needs):
    """The requirements that are not met."""
    return [need for need in needs if not need.ok()]


def checklist(needs):
    """(text, all_ok): one line per requirement, with the fix under each failing one."""
    lines, good = [], True
    for need in needs:
        if need.ok():
            lines.append(f"  [ok]      {need.name}")
        else:
            good = False
            lines.append(f"  [missing] {need.name}\n            -> {need.fix}")
    return "\n".join(lines), good


def problems(command):
    """Message to show if the command cannot run yet, else None."""
    missing = failures(requirements(command))
    if not missing:
        return None
    by_fix = {}
    for need in missing:  # the same fix is shown once
        by_fix.setdefault(need.fix, []).append(need.name)
    lines = ["This command cannot run yet. Missing:", ""]
    for fix, names in by_fix.items():
        lines.append("  - " + ", ".join(names) + f"\n      {fix}")
    lines += ["", "Run `python3 -m photo_organizer doctor` for the full checklist."]
    return "\n".join(lines)


def doctor():
    text, good = checklist(requirements("review"))
    print("Checking what Photo Organizer needs:\n")
    print(text)
    print()
    print("Everything is in place." if good else "Fix the missing items above, then run doctor again.")
    return 0 if good else 1


# ---------- setup ----------

def setup_steps(have_uv, have_osxphotos):
    """The install steps still to do, in order."""
    steps = []
    if not have_uv:
        steps.append("uv")
    if not have_osxphotos:
        steps.append("osxphotos")
    return steps


def find_uv():
    found = shutil.which("uv")
    if found:
        return found
    candidate = pathlib.Path.home() / ".local" / "bin" / "uv"
    return str(candidate) if candidate.exists() else None


def ask(question):
    return input(f"{question} (yes/no) > ").strip().casefold() in ("y", "yes")


def setup():
    if platform.system() != "Darwin":
        print("Photo Organizer only runs on a Mac.")
        return 1
    print("Setting up Photo Organizer. Each install step asks first.\n")
    uv = find_uv()
    steps = setup_steps(uv is not None, TOOL_PYTHON.exists())
    if "uv" in steps:
        print("1. uv is a small tool that installs Python programs (https://docs.astral.sh/uv/).")
        if not ask("   Install uv now? This runs: curl -LsSf https://astral.sh/uv/install.sh | sh"):
            print("   Skipped. Install uv yourself, then run setup again.")
            return 1
        if subprocess.run("curl -LsSf https://astral.sh/uv/install.sh | sh", shell=True).returncode:
            print("   The uv install failed. See the messages above.")
            return 1
        uv = find_uv()
        if uv is None:
            print("   uv installed but was not found. Open a new Terminal window and run setup again.")
            return 1
    else:
        print("1. uv is already installed.")
    if "osxphotos" in steps:
        print("2. osxphotos reads your Photos library (https://github.com/RhetTbull/osxphotos).")
        if not ask("   Install osxphotos now? This runs: uv tool install --python 3.13 osxphotos"):
            print("   Skipped. Nothing works without it.")
            return 1
        if subprocess.run([uv, "tool", "install", "--python", "3.13", "osxphotos"]).returncode:
            print("   The osxphotos install failed. See the messages above.")
            return 1
    else:
        print("2. osxphotos is already installed.")
    print("3. Terminal needs Full Disk Access so it can read the Photos library.")
    print("   I can open that settings page. Turn on Terminal there, then quit and reopen Terminal.")
    if ask("   Open it now?"):
        subprocess.run(["open", FULL_DISK_ACCESS])
        input("   Press Return when you have done it (and reopened Terminal if it asked) > ")
    print("\nChecking the result:\n")
    python = TOOL_PYTHON if TOOL_PYTHON.exists() else pathlib.Path(sys.executable)
    return subprocess.run([str(python), "-B", "-m", "photo_organizer", "doctor"], cwd=PROJECT).returncode
