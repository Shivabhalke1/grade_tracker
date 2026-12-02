"""JSON file persistence for a GradeBook."""
import json
from pathlib import Path

from .core import GradeBook

DEFAULT_PATH = Path("gradebook.json")


def load(path: Path = DEFAULT_PATH) -> GradeBook:
    path = Path(path)
    if not path.exists():
        return GradeBook()
    with path.open("r", encoding="utf-8") as f:
        return GradeBook.from_dict(json.load(f))


def save(book: GradeBook, path: Path = DEFAULT_PATH) -> None:
    with Path(path).open("w", encoding="utf-8") as f:
        json.dump(book.to_dict(), f, indent=2)
