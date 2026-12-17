"""Open the small plain tables and the larger losslessly compressed tables."""
import csv
import lzma
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def rows(name):
    """Yield dictionaries without extracting the entire trial archive."""
    plain = DATA / (name + ".csv")
    path = plain if plain.exists() else plain.with_suffix(".csv.xz")
    opener = open if path == plain else lzma.open
    with opener(path, "rt", encoding="utf-8", newline="") as handle:
        yield from csv.DictReader(handle)
