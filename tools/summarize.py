#!/usr/bin/env python3
"""Pivot a results.csv into a size x stride table of medians.

Works with both kits: E1 (ns_per_update) and E2 (events_per_update). Handy for
quoting exact numbers in the report and for checking claims made in it.

Examples:
    python3 tools/summarize.py e1/L1/results.csv
    python3 tools/summarize.py e2/programs/cm1/L2/results.csv --strides 64 128 256
    python3 tools/summarize.py e1/L2/results.csv --sizes 1M 2M 4M
"""
import argparse
import csv
import statistics
from collections import defaultdict

SUFFIX = {"K": 1024, "M": 1024 ** 2}


def parse_size(text):
    text = text.upper().rstrip("IB")
    if text and text[-1] in SUFFIX:
        return int(float(text[:-1]) * SUFFIX[text[-1]])
    return int(text)


def human(n):
    for unit, mult in (("MiB", 1024 ** 2), ("KiB", 1024)):
        if n >= mult:
            return f"{n / mult:g} {unit}"
    return f"{n} B"


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv")
    p.add_argument("--strides", nargs="+", type=parse_size, help="strides to show (bytes, 1K, ...)")
    p.add_argument("--sizes", nargs="+", type=parse_size, help="array sizes to show")
    args = p.parse_args()

    with open(args.csv, newline="") as f:
        rows = list(csv.DictReader(f))
    if "ns_per_update" in rows[0]:
        size_key, metric, unit = "working_set_bytes", "ns_per_update", "ns/update"
    else:
        size_key, metric, unit = "array_bytes", "events_per_update", f"{rows[0]['event']} per update"

    samples = defaultdict(list)
    for r in rows:
        samples[int(r[size_key]), int(r["stride_bytes"])].append(float(r[metric]))
    sizes = sorted({s for s, _ in samples})
    strides = sorted({t for _, t in samples})
    if args.sizes:
        sizes = [s for s in sizes if s in args.sizes]
    if args.strides:
        strides = [t for t in strides if t in args.strides]

    print(f"Median {unit} (rows: array size, columns: stride)\n")
    print("| size | " + " | ".join(human(t) for t in strides) + " |")
    print("| ---: | " + " | ".join("---:" for _ in strides) + " |")
    for s in sizes:
        cells = []
        for t in strides:
            v = samples.get((s, t))
            cells.append(f"{statistics.median(v):.4g}" if v else "")
        print(f"| {human(s)} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
