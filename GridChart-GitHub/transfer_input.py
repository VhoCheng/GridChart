"""Prepare the RTE transfer input from a local copy of the full DATA_S.npz."""
import argparse
import hashlib
from pathlib import Path
import zipfile

import numpy as np


MIB = 1024 * 1024
SOURCE_SIZE = 2046096841
SOURCE_SHA = "e6bb851a89f58f6874df1788641204fcc60a2666d8e3b13c038676a56cd94056"
PREFIX_SHA = {
    16: "1ddea27c17eb6663a31e5b7241d3743904d6191fb5ad0bb1d3f3f492c9e45993",
    112: "c8a27118b81334bf73b86b0c4122bd19eb5638732011daa736ff5b304d421f2d",
    180: "f915834fbd4f2a99ebc9c9cf96aaeba881b09aa3135ca6f30d8aeb9db13c8f28",
}
RMS_SHA = {
    990: "acf027eeb077b05e63cd8a49b4d2f181860591d2c367ee0caff769888450a3d1",
    1110: "01f8d22f6196dbd57db6f8cdf1ce184aa1a82ad08ffcbdb9141ade3106714180",
}


def berkeley_digest(path):
    """Hash every image and recording read by the Berkeley panel experiment."""
    commit = "87765a5daef19e4a5809c0db18500e95ebb2db81"
    rows, roots, seen = [], set(), set()
    with zipfile.ZipFile(path) as z:
        if z.comment != commit.encode("ascii"):
            raise ValueError("Unexpected Berkeley ZIP commit")
        for p in sorted(z.namelist()):
            if "/Event_Library/" not in p:
                continue
            name = p.rsplit("/", 1)[-1]
            raw = name.endswith("_raw_data.csv") and not name.startswith(".")
            if not raw and name not in ("L.png", "C.png"):
                continue
            root, rel = p.split("/", 1)
            roots.add(root)
            if rel in seen or any(c in rel for c in ("\n", "\r", "\\")):
                raise ValueError("Duplicate or ambiguous Berkeley entry")
            seen.add(rel)
            h = hashlib.sha256()
            with z.open(p) as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            rows.append(h.hexdigest() + "  " + rel + "\n")
    if len(rows) != 125:
        raise ValueError("Expected 60 images and 65 device recordings")
    if len(roots) != 1 or not roots <= {"pmu_event_library-master", "pmu_event_library-" + commit}:
        raise ValueError("Unexpected Berkeley ZIP root")
    return hashlib.sha256("".join(rows).encode("utf-8")).hexdigest()


def verify_source(stream):
    """Verify the LFS object and the byte ranges used for the original study."""
    if stream.seek(0, 2) != SOURCE_SIZE:
        raise ValueError("Expected the complete 2046096841-byte DATA_S.npz file")
    stream.seek(0)
    digest = hashlib.sha256()
    for count, block in enumerate(iter(lambda: stream.read(MIB), b""), 1):
        digest.update(block)
        if count in PREFIX_SHA and digest.hexdigest() != PREFIX_SHA[count]:
            raise ValueError(f"Source SHA-256 mismatch at {count} MiB")
    if digest.hexdigest() != SOURCE_SHA:
        raise ValueError("Source SHA-256 differs from the published Git LFS object")
    stream.seek(0)


def read_records(member, count=990):
    """Read the embedded NPY header, then decompress one record at a time."""
    fmt = np.lib.format
    version = fmt.read_magic(member)
    readers = {(1, 0): fmt.read_array_header_1_0, (2, 0): fmt.read_array_header_2_0}
    if version not in readers:
        raise ValueError(f"Unexpected NPY version {version}")
    shape, fortran_order, dtype = readers[version](member)
    if shape != (12053, 6, 21000) or fortran_order or dtype != np.dtype("<f8"):
        raise ValueError(f"Unexpected RTE layout {shape}, {fortran_order}, {dtype}")

    out = np.empty((count, 2, 3, 120), dtype="<f8")
    nbytes = 6 * 21000 * dtype.itemsize
    for i in range(len(out)):
        buf = member.read(nbytes)
        if len(buf) != nbytes:
            raise ValueError(f"Truncated DATA_S.npy at record {i}")
        record = np.frombuffer(buf, dtype=dtype).reshape(6, 21000)
        # Physical units per stored unit. The output puts current before voltage.
        for k, offset, scale in [(0, 3, 4.314), (1, 0, 18.310)]:
            a = record[offset:offset + 3, 22 * 128:142 * 128].reshape(3, 120, 128) * scale
            out[i, k] = np.sqrt((a * a).mean(2))
    return out


def verify_rms(out, count):
    """Check the exact study array before saving or using it as a bank."""
    if (out.shape != (count, 2, 3, 120) or out.dtype != np.dtype("<f8")
            or not out.flags.c_contiguous):
        raise ValueError(f"Expected {count} C-order records of RMS values")
    digest = hashlib.sha256(memoryview(out).cast("B")).hexdigest()
    if digest != RMS_SHA[count]:
        raise ValueError(f"RMS values differ from the study. Observed SHA-256 {digest}")
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="full RTE DATA_S.npz")
    parser.add_argument("output", nargs="?", type=Path, help="new .npy file")
    parser.add_argument("--records", type=int, choices=(990, 1110), default=990)
    args = parser.parse_args()
    if args.output is None:
        args.output = Path(f"rte{args.records}.npy")
    if args.output.suffix != ".npy" or args.output.exists():
        parser.error("Select a new .npy output path")
    with args.archive.open("rb") as source:
        verify_source(source)
        with zipfile.ZipFile(source) as archive, archive.open("DATA_S.npy") as member:
            out = read_records(member, args.records)
    digest = verify_rms(out, args.records)
    with args.output.open("xb") as dest:
        np.save(dest, out, allow_pickle=False)
    print(args.output, out.shape, digest)


if __name__ == "__main__":
    main()
