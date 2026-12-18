"""What Vivid Diary keeps and how it saves it.

It manages "Task Tracker" (Prioritized actionable items), stores them as
"Markdown Ledger" (Plain-text Markdown table file) and finds them with
"Tag Filter" (Filter records by tag).
"""

import json
import os
import tempfile
from pathlib import Path

TITLE_MAX = 119
TAG_MAX = 22
LIST_LIMIT = 30
DATA_FILE = "items.md"


class StoreError(Exception):
    """The data file is damaged or a value is not acceptable."""


def clean(text, limit):
    """Collapse control characters and repeated spaces, then cut to `limit`."""
    spaced = "".join(" " if not c.isprintable() else c for c in text)
    return " ".join(spaced.split())[:limit].rstrip()


NOUN = "task"
PRIORITY_LABEL = "priority"
DEFAULT_TAG = "todo"
DEFAULT_PRIORITY = 3
MAX_PRIORITY = 5


def describe(item):
    """One line of text for an entry."""
    return f"[{item.id}] P{item.priority} #{item.tag} {item.title}"



class Item:
    """One entry of the list."""

    def __init__(self, id, title, tag, priority):
        self.id, self.title, self.tag, self.priority = id, title, tag, priority

    @classmethod
    def new(cls, id, title, tag, priority):
        """Build a checked entry; an empty tag becomes the default tag."""
        title = clean(title, TITLE_MAX)
        if not title:
            raise StoreError("the title must not be empty")
        if not 0 <= priority <= MAX_PRIORITY:
            raise StoreError(f"{PRIORITY_LABEL} must be between 0 and {MAX_PRIORITY}")
        tag = clean(tag.lstrip("#"), TAG_MAX) or DEFAULT_TAG
        return cls(id, title, tag, priority)


TABLE_HEADER = "| id | priority | tag | title |\n| --- | --- | --- | --- |\n"


def _escape(text):
    return text.replace("\\", "\\\\").replace("|", "\\|")


def _split_cells(line):
    cells, chars = [""], iter(line.strip())
    for char in chars:
        if char == "\\":
            cells[-1] += next(chars, "")
        elif char == "|":
            cells.append("")
        else:
            cells[-1] += char
    return [cell.strip() for cell in cells]


def encode(items):
    """A Markdown table with one row per entry."""
    return TABLE_HEADER + "".join(f"| {i.id} | {i.priority} | {_escape(i.tag)} | {_escape(i.title)} |\n" for i in items)


def decode(text):
    if not text.strip():
        return []
    lines = text.splitlines()
    if not lines[0].startswith("| id"):
        raise StoreError("the table header is missing")
    items = []
    for number, line in enumerate(lines[2:], 3):
        if not line.strip():
            continue
        cells = _split_cells(line)
        try:
            if len(cells) != 6:
                raise ValueError
            items.append(Item.new(int(cells[1]), cells[4], cells[3], int(cells[2])))
        except (ValueError, StoreError):
            raise StoreError(f"line {number} is not a valid table row") from None
    return items



QUERY_HELP = "list entries with a tag, for example work or #work"
SMOKE_ARG = "smoke"


def query(items, arg):
    """Entries whose tag equals `arg` (ignoring case and a leading #); an empty
    argument matches everything."""
    wanted = arg.strip().lstrip("#").lower()
    return [i for i in items if not wanted or i.tag.lower() == wanted]



class Store:
    """The list on disk, one file inside a data folder."""

    def __init__(self, folder):
        self.path = Path(folder) / DATA_FILE

    def load(self):
        """All entries; an empty list when nothing was saved yet."""
        if not self.path.exists():
            return []
        return decode(self.path.read_text(encoding="utf-8"))

    def save(self, items):
        """Write the list in one step, so a crash never leaves half a file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(dir=self.path.parent)
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(encode(items))
        os.replace(name, self.path)

    def add(self, title, tag="", priority=None):
        """Add an entry and return it."""
        items = self.load()
        priority = DEFAULT_PRIORITY if priority is None else priority
        item = Item.new(max((i.id for i in items), default=0) + 1, title, tag, priority)
        self.save([*items, item])
        return item

    def remove(self, item_id):
        """Remove an entry by number; return whether it existed."""
        items = self.load()
        kept = [i for i in items if i.id != item_id]
        if len(kept) == len(items):
            return False
        self.save(kept)
        return True

    def find(self, arg):
        """Entries matching `arg` using this tool's query."""
        return query(self.load(), arg)
