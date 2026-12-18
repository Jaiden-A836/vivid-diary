"""Command line entry of Vivid Diary: opens the window, or works from the terminal."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import __version__, store as data

SUPPORTED_PLATFORMS = ()


def default_folder():
    """Where the data lives unless `--data` says otherwise."""
    return Path.home() / ".vivid-diary"


def smoke():
    """Add, find and remove an entry in a temporary folder; used by `--smoke`."""
    with tempfile.TemporaryDirectory() as folder:
        store = data.Store(folder)
        item = store.add("smoke test entry", "smoke")
        found = len(store.find(data.SMOKE_ARG))
        removed = store.remove(item.id)
        return {"project": "vivid-diary", "added": item.id, "found": found, "removed": removed}


def main(argv=None):
    """Run the program and return the exit code."""
    parser = argparse.ArgumentParser(prog="vivid-diary", description="Vivid Diary - Vivid Diary is a workflow helper built in Rust that keeps a list of Task Tracker in a Markdown Ledger file and finds them with Tag Filter. It opens in a browser window, also works from the terminal, has no dependencies and is covered by tests.")
    parser.add_argument("--data", type=Path, default=None, help="folder for the data file (default: ~/.vivid-diary)")
    parser.add_argument("--smoke", action="store_true", help="try the tool in a temporary folder and print a JSON summary")
    parser.add_argument("--version", action="version", version="vivid-diary " + __version__)
    commands = parser.add_subparsers(dest="command")
    add = commands.add_parser("add", help=f"add a {data.NOUN}")
    add.add_argument("title")
    add.add_argument("--tag", default="")
    add.add_argument("--priority", type=int, default=None, help=data.PRIORITY_LABEL)
    listing = commands.add_parser("list", help=f"list {data.NOUN}s")
    listing.add_argument("query", nargs="?", default="", help=data.QUERY_HELP)
    remove = commands.add_parser("remove", help=f"remove a {data.NOUN} by number")
    remove.add_argument("id", type=int)
    args = parser.parse_args(argv)
    if SUPPORTED_PLATFORMS and not sys.platform.startswith(SUPPORTED_PLATFORMS):
        print("Vivid Diary supports Windows, macOS and Linux only.", file=sys.stderr)
        return 2
    if args.smoke:
        print(json.dumps(smoke()))
        return 0
    store = data.Store(args.data or default_folder())
    try:
        if args.command == "add":
            print("added: " + data.describe(store.add(args.title, args.tag, args.priority)))
        elif args.command == "list":
            for item in store.find(args.query)[: data.LIST_LIMIT]:
                print(data.describe(item))
        elif args.command == "remove":
            if not store.remove(args.id):
                print(f"error: no {data.NOUN} with number {args.id}", file=sys.stderr)
                return 1
            print("removed")
        else:
            from . import ui

            ui.run(store)
    except data.StoreError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except ImportError:
        print("The window needs tkinter. On Linux install it with: sudo apt install python3-tk", file=sys.stderr)
        return 1
    except Exception as error:  # a missing display raises tkinter.TclError
        print(f"Cannot open the window: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
