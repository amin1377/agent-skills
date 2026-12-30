#!/usr/bin/env python3
"""Where did the tokens go? Reads Claude Code transcripts (*.jsonl) below a folder.

Usage: token_use.py FOLDER [--since ISO_TIME] [--until ISO_TIME] [--items N] [--top 10]
                    [--weights read,write,output]

Weighted use counts cache reads 0.1, cache writes 1.25, plain input 1 and output 5 by default.
A "reload" is a step that writes more than half of the previous history to the cache again.
The transcript format is not a public interface; if a run prints nothing, look at a line of a
file and adapt load(). Only totals are printed, no conversation text.
"""
import argparse
import collections
import datetime as dt
import json
import pathlib
import statistics

BANDS = [(60, "under 1 min"), (240, "1 to 4 min"), (300, "4 to 5 min"), (900, "5 to 15 min"),
         (3600, "15 to 60 min"), (float("inf"), "over 1 h")]


def when(s):
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def load(path):
    """One entry per model message: usage is repeated on every line that belongs to it."""
    steps = {}
    with open(path, errors="replace") as fh:
        for line in fh:
            if '"usage"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            msg = entry.get("message")
            if entry.get("type") != "assistant" or not isinstance(msg, dict) or not msg.get("usage"):
                continue
            if msg.get("model") == "<synthetic>" or "timestamp" not in entry:
                continue
            steps[msg.get("id")] = (when(entry["timestamp"]), msg.get("model", "?"), msg["usage"])
    return sorted(steps.values(), key=lambda s: s[0])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=pathlib.Path)
    ap.add_argument("--since", type=when)
    ap.add_argument("--until", type=when)
    ap.add_argument("--items", type=int, help="finished work items, for a cost per item")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--weights", default="0.1,1.25,5")
    args = ap.parse_args()
    w_read, w_write, w_out = map(float, args.weights.split(","))

    total = collections.defaultdict(collections.Counter)
    pauses = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    agents = []
    for path in args.folder.rglob("*.jsonl"):
        if args.since and path.stat().st_mtime < args.since.timestamp():
            continue
        kind = "subagent" if "subagents" in path.parts else "session"
        prev = None
        cost = steps = biggest = reloads = 0
        model = "?"
        for t, model, u in load(path):
            read = u.get("cache_read_input_tokens") or 0
            write = u.get("cache_creation_input_tokens") or 0
            plain = u.get("input_tokens") or 0
            out = u.get("output_tokens") or 0
            size = read + write + plain
            inside = not (args.since and t < args.since) and not (args.until and t > args.until)
            if inside:
                c = total[f"{model} ({kind})"]
                parts = {"read": w_read * read, "write": w_write * write + plain, "output": w_out * out}
                for k, v in parts.items():
                    c[k] += v
                c["steps"] += 1
                c["history"] += size
                cost += sum(parts.values())
                steps += 1
                biggest = max(biggest, size)
                if prev:
                    pause = (t - prev[0]).total_seconds()
                    lost = prev[1] > 20000 and write > 0.5 * prev[1]
                    band = next(name for limit, name in BANDS if pause < limit)
                    pauses[kind][band][0] += 1
                    pauses[kind][band][1] += lost
                    if lost:
                        c["reload"] += w_write * write
                        reloads += 1
            prev = (t, size)
        if steps:
            agents.append((cost, model, steps, biggest, reloads, path.stem))

    if not agents:
        raise SystemExit("no steps found in that folder and period")
    everything = sum(a[0] for a in agents)
    print(f"{len(agents)} conversations, {everything / 1e6:.1f}M weighted tokens"
          + (f", {everything / 1e6 / args.items:.2f}M per item" if args.items else ""))
    print("\nmodel                                share  weighted  read write output  reloads  mean history")
    for name, c in sorted(total.items(), key=lambda x: -sum(x[1][k] for k in ("read", "write", "output"))):
        s = c["read"] + c["write"] + c["output"]
        if not s:
            continue
        print(f"{name:36s} {s / everything:5.0%} {s / 1e6:8.1f}M {c['read'] / s:5.0%} {c['write'] / s:5.0%} "
              f"{c['output'] / s:6.0%} {c['reload'] / s:8.0%} {c['history'] / c['steps'] / 1000:12.0f}k")
    print("\npause before a step: steps, cache lost")
    for kind, bands in pauses.items():
        for _, name in BANDS:
            if name in bands:
                n, lost = bands[name]
                print(f"  {kind:9s} {name:13s} {n:6d} {lost:6d}  {lost / n:4.0%}")
    print(f"\nmedian conversation {statistics.median(a[0] for a in agents) / 1e6:.2f}M. Most expensive:")
    for cost, model, steps, biggest, reloads, name in sorted(agents, reverse=True)[: args.top]:
        print(f"  {cost / 1e6:6.2f}M  {steps:4d} steps  history up to {biggest // 1000}k  {reloads} reloads  {model}  {name[:24]}")


if __name__ == "__main__":
    main()
