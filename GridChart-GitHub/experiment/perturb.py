"""Apply each transformation to the full publisher image before splitting."""
import argparse
import io
import multiprocessing as mp
from pathlib import Path

import panel_fit as m
import support as s
from PIL import Image


def picture(img, style):
    if style == "jpeg90":
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90, subsampling=2)
        buf.seek(0)
        with Image.open(buf) as compressed:
            return compressed.convert("RGB")
    if style == "small":
        size = tuple(round(0.75 * x) for x in img.size)
        return img.resize(size, Image.Resampling.LANCZOS)
    raise ValueError(f"Unknown transformation {style}")


def run(task):
    return s.job(task, transform=picture)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Berkeley ZIP")
    parser.add_argument("output", nargs="?", default="perturb_support.csv")
    parser.add_argument("workers", nargs="?", type=int, default=32)
    args = parser.parse_args()
    if args.archive.suffix != ".zip":
        parser.error("Supply a Berkeley .zip file")
    tasks = [(key, kind, style) for key, kind, _ in m.setup(args.archive)
             for style in ("jpeg90", "small")]
    with mp.get_context("fork").Pool(args.workers) as pool:
        rows = [row for batch in pool.imap(run, tasks) for row in batch]
    m.save(args.output, sorted(rows, key=str))
