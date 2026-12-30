#!/usr/bin/env python3
"""Build the paired work list for run_pairs.sh from two `run_vtr_task -system scripts` run dirs.

Usage: make_pairs.py A_RUN_DIR B_RUN_DIR [-o pairs.tsv]

Each run dir is the task's run00N directory containing <arch>/<circuit>/<params>/vtr_flow.sh.
Output (tab-separated, longest estimated runtime first):
    name  est_seconds  est_mem_bytes  A_script  B_script
Circuits present on only one side are reported on stderr and skipped.
"""
import argparse
import re
import sys
from pathlib import Path

EST_RE = {
    "time": re.compile(r"^VTR_RUNTIME_ESTIMATE_SECONDS=(\S+)", re.M),
    "mem": re.compile(r"^VTR_MEMORY_ESTIMATE_BYTES=(\S+)", re.M),
}


def estimates(script: Path):
    text = script.read_text(errors="replace")
    out = {}
    for key, rx in EST_RE.items():
        m = rx.search(text)
        try:
            out[key] = float(m.group(1)) if m else -1.0
        except ValueError:
            out[key] = -1.0
    return out["time"], out["mem"]


def scripts_by_name(run_dir: Path):
    return {str(p.parent.relative_to(run_dir)): p for p in run_dir.rglob("vtr_flow.sh")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a_run", type=Path)
    ap.add_argument("b_run", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=Path("pairs.tsv"))
    args = ap.parse_args()

    a, b = scripts_by_name(args.a_run.resolve()), scripts_by_name(args.b_run.resolve())
    if not a or not b:
        sys.exit(f"no vtr_flow.sh found under {args.a_run if not a else args.b_run}")
    for name in sorted(set(a) ^ set(b)):
        side = "A" if name in a else "B"
        print(f"skip {name}: only on side {side}", file=sys.stderr)

    rows = []
    for name in set(a) & set(b):
        t, m = estimates(a[name])
        rows.append((name, t, m, a[name], b[name]))
    rows.sort(key=lambda r: (-r[1], r[0]))

    with args.output.open("w") as fh:
        for name, t, m, sa, sb in rows:
            fh.write(f"{name}\t{t:.0f}\t{m:.0f}\t{sa}\t{sb}\n")
    total = sum(r[1] for r in rows if r[1] > 0)
    print(f"{len(rows)} pairs -> {args.output}; sum of estimates {total/3600:.1f} h "
          f"({sum(1 for r in rows if r[1] < 0)} without estimate)")


if __name__ == "__main__":
    main()
