"""Command line entry point: python -m photo_organizer <command>."""

import importlib
import sys

COMMANDS = {
    "organise": ("organize", "Sort photos into folders and albums by place and year."),
    "export": ("export", "Copy one album's original files to a folder, ready to upload."),
    "audit": ("audit", "After uploading, delete from Photos what you chose not to keep."),
    "review": ("review", "Pick the best shot from groups of similar photos in an album."),
}


def usage():
    width = max(len(name) for name in COMMANDS)
    lines = ["usage: python -m photo_organizer <command> [options]", "", "commands:"]
    lines += [f"  {name.ljust(width)}  {text}" for name, (_, text) in COMMANDS.items()]
    lines += ["", "Run a command with --help for its options."]
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(usage())
        return 0
    command, rest = argv[0], argv[1:]
    if command not in COMMANDS:
        print(f"Unknown command: {command}\n\n{usage()}", file=sys.stderr)
        return 2
    module = importlib.import_module(f"photo_organizer.{COMMANDS[command][0]}")
    sys.argv = [f"photo_organizer {command}"] + rest
    return module.main() or 0


if __name__ == "__main__":
    sys.exit(main())
