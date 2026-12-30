#!/usr/bin/env python3
"""Diff two VTR parse_results.txt files circuit by circuit (side A vs side B).

Usage: compare_results.py A/parse_results.txt B/parse_results.txt [--times done.csv]
                          [--tol 0.0] [--ignore col,col] [--md]

Rows are joined on (arch, circuit, script_params). Columns are classified as
  metadata : revision/build/host/rundir (ignored)
  runtime  : name contains "time" or "mem"  -> geomean B/A ratio
  qor      : everything else                -> must match exactly (or within --tol, relative)
--times adds the paired wall times recorded by run_pairs.sh (name = arch/circuit/params).
Exit code 1 if any QoR column differs, else 0.
"""
import argparse
import csv
import math
import sys
from pathlib import Path

KEY = ("arch", "circuit", "script_params")
META = {"vpr_revision", "vpr_build_info", "vpr_compiler", "vpr_compiled", "hostname", "rundir", "error"}


def load(path: Path):
    with path.open(newline="") as fh:
        rows = list(csv.reader(fh, delimiter="\t"))
    header = [h for h in rows[0] if h != ""]
    key_idx = [header.index(k) for k in KEY if k in header]
    table = {}
    for r in rows[1:]:
        if not any(r):
            continue
        r = (r + [""] * len(header))[: len(header)]
        table[tuple(r[i] for i in key_idx)] = dict(zip(header, r))
    return header, table


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def same(a, b, tol):
    if a == b:
        return True
    fa, fb = num(a), num(b)
    if fa is None or fb is None or tol <= 0:
        return False
    return abs(fa - fb) <= tol * max(abs(fa), abs(fb), 1e-12)


def geomean(ratios):
    r = [x for x in ratios if x and x > 0]
    return math.exp(sum(math.log(x) for x in r) / len(r)) if r else None


def load_times(path: Path):
    out = {}
    with path.open(newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get("rc_a") == "0" and row.get("rc_b") == "0":
                out[row["name"]] = (num(row["wall_a"]), num(row["wall_b"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--times", type=Path, help="done.csv from run_pairs.sh")
    ap.add_argument("--tol", type=float, default=0.0, help="relative tolerance for numeric QoR columns")
    ap.add_argument("--ignore", default="", help="extra comma-separated columns to ignore")
    ap.add_argument("--md", action="store_true", help="markdown tables (default: plain text)")
    args = ap.parse_args()

    ha, ta = load(args.a)
    hb, tb = load(args.b)
    ignore = META | {c for c in args.ignore.split(",") if c}
    cols = [c for c in ha if c in hb and c not in KEY and c not in ignore]
    runtime_cols = [c for c in cols if "time" in c or "mem" in c]
    qor_cols = [c for c in cols if c not in runtime_cols]
    times = load_times(args.times) if args.times else {}

    keys = sorted(set(ta) & set(tb))
    for k in sorted(set(ta) ^ set(tb)):
        print(f"WARN only on side {'A' if k in ta else 'B'}: {'/'.join(k)}", file=sys.stderr)

    sep = " | " if args.md else "  "
    diffs_per_col = {c: 0 for c in qor_cols}
    ratios = {c: [] for c in runtime_cols}
    wall = []
    exact = 0
    print(f"Circuits compared: {len(keys)}   QoR columns: {len(qor_cols)}   runtime columns: {len(runtime_cols)}\n")
    print("## Per-circuit QoR differences" if args.md else "Per-circuit QoR differences")
    for k in keys:
        ra, rb = ta[k], tb[k]
        d = [(c, ra[c], rb[c]) for c in qor_cols if not same(ra[c], rb[c], args.tol)]
        for c, _, _ in d:
            diffs_per_col[c] += 1
        for c in runtime_cols:
            fa, fb = num(ra[c]), num(rb[c])
            if fa and fb and fa > 0 and fb > 0:
                ratios[c].append(fb / fa)
        name = "/".join(k)
        if name in times and all(times[name]):
            wall.append(times[name][1] / times[name][0])
        if d:
            print(f"- {name}: " + "; ".join(f"{c} {a} -> {b}" for c, a, b in d))
        else:
            exact += 1
    print(f"\nExact QoR match: {exact}/{len(keys)} circuits")
    changed = {c: n for c, n in diffs_per_col.items() if n}
    if changed:
        print("Columns differing (circuit count): " + ", ".join(f"{c}={n}" for c, n in sorted(changed.items(), key=lambda x: -x[1])))

    print("\n## Runtime and memory, geomean B/A" if args.md else "\nRuntime and memory, geomean B/A")
    if args.md:
        print("| column | geomean B/A | circuits |\n|---|---:|---:|")
    for c in runtime_cols:
        g = geomean(ratios[c])
        if g is not None:
            print(f"| {c} | {g:.3f} | {len(ratios[c])} |" if args.md else f"{c:32s} {g:7.3f}  (n={len(ratios[c])})")
    if wall:
        g = geomean(wall)
        print(f"| paired wall time (done.csv) | {g:.3f} | {len(wall)} |" if args.md else f"{'paired wall time (done.csv)':32s} {g:7.3f}  (n={len(wall)})")
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
