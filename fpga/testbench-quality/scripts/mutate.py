#!/usr/bin/env python3
"""Single-fault test of a self-checking Verilog/SystemVerilog testbench, using Icarus Verilog.

Usage: mutate.py --rtl design.sv --tb tb_design.sv [-I DIR] [--cwd DIR] [-n 60] [-j 4]
                 [--limit 900] [-o out.json] [--seed 1] [--define NAME[=V] ...]

Makes copies of the RTL with one small fault each and runs every copy on the unchanged
testbench. A copy that still passes is a survivor: a gap in the testbench or an equivalent
change. The testbench must print a line starting with PASS on success, and a line containing
FAIL, ERROR or MISMATCH for a problem ("0 errors" is fine). A copy is stopped at its first error.

Only one RTL file is changed; name further sources after "--". Exit code: 0 no survivors,
1 survivors, 2 the unchanged design does not pass.
"""
import argparse
import hashlib
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

BAD = re.compile(r"\b(FAIL|FAILED|ERROR|MISMATCH)\b(?!S?\s*[:=]?\s*0\b)")
RESET = re.compile(r"\bif\s*\(\s*[!~]?\s*(rst|reset|srst|arst|areset)\w*\s*\)")
SKIP = re.compile(r"^\s*(`|module\b|parameter\b|localparam\b|generate\b|endgenerate|genvar|import\b|typedef|"
                  r"input\b|output\b|(logic|reg|bit|int|integer)\b[^=]*;|for\s*\(|initial\b|assert|\.\w+\s*\()|\bgenvar\b|\$error|\$fatal|\$clog2")


def blank(text):
    """Same text with comments and strings replaced by spaces, so that positions stay valid."""
    spaces = lambda m: re.sub(r"[^\n]", " ", m[0])
    text = re.sub(r"/\*.*?\*/", spaces, text, flags=re.S)
    text = re.sub(r"//[^\n]*", spaces, text)
    return re.sub(r'"[^"\n]*"', spaces, text)


def sites(lines):
    """All possible faults as (class, line index, start, end, replacement)."""
    found = []
    depth, reset_depth = 0, None
    for i, line in enumerate(lines):
        add = lambda cls, m, new, g=0: found.append((cls, i, m.start(g), m.end(g), new))
        begins, ends = len(re.findall(r"\bbegin\b", line)), len(re.findall(r"\bend\b", line))
        # an assignment in a reset branch is removed: the register keeps its value
        assign = re.compile(r"([A-Za-z_][\w\[\]:.+\- ]*?)\s*<=\s*([^;]+);")
        if reset_depth is None and (r := RESET.search(line)):
            if begins:
                reset_depth = depth + 1
            tail = line[r.end():]
            for m in assign.finditer(re.sub(r"\bbegin\b", "     ", tail)):
                found.append(("reset", i, r.end() + m.start(), r.end() + m.end(), ";"))
        elif reset_depth is not None and depth == reset_depth and re.search(r"\bend\b.*\belse\b", line):
            reset_depth = None                          # the branch without reset starts here
        elif reset_depth is not None and depth >= reset_depth:
            for m in assign.finditer(line):
                add("reset", m, ";")
        depth += begins - ends
        if reset_depth is not None and depth < reset_depth:
            reset_depth = None
        if SKIP.search(line):
            continue
        for m in re.finditer(r"&&", line): add("logic", m, "||")
        for m in re.finditer(r"\|\|", line): add("logic", m, "&&")
        for m in re.finditer(r"(?<![=!])==(?!=)", line): add("compare", m, "!=")
        for m in re.finditer(r"(?<![<>=!-])<(?![<=])", line): add("bound", m, "<=")
        for m in re.finditer(r"(?<![<>=-])>(?![>=])", line): add("bound", m, ">=")
        for m in re.finditer(r"(?<![<>])>=", line): add("bound", m, ">")
        for m in re.finditer(r"(?<=[\w\])}] )(-)(?= [A-Za-z_(\d])", line): add("arith", m, "+", 1)
        for m in re.finditer(r"(?<=[\w\])}] )(\+)(?= [A-Za-z_(\d])", line): add("arith", m, "-", 1)
        for m in re.finditer(r"\bif\s*\((.*)\)\s*(begin\b|[\w{].*<=)", line):
            if m[1].count("(") == m[1].count(")"):
                add("enable", m, "1'b1", 1)
                add("enable", m, "1'b0", 1)
        for m in re.finditer(r"(?<![\w!=])!(?=[A-Za-z_(])", line): add("invert", m, "")
        for m in re.finditer(r"(?<![\w'])(\d+)'d(\d+)\b", line):
            if int(m[2]) + 1 < 2 ** int(m[1]):
                add("const", m, f"{m[1]}'d{int(m[2]) + 1}")
        for m in re.finditer(r"\?([^:?]+):([^;:?]+);", line): add("select", m, f"?{m[2]}:{m[1]};")
    return found


def spread(found, seed):
    """Random order that takes the classes in turn, so that no class dominates."""
    rng, by_class = random.Random(seed), {}
    for f in found:
        by_class.setdefault(f[0], []).append(f)
    for group in by_class.values():
        rng.shuffle(group)
    order = []
    while any(by_class.values()):
        order += [by_class[k].pop() for k in sorted(by_class) if by_class[k]]
    return order


def main():
    argv, extra = sys.argv[1:], []
    if "--" in argv:
        argv, extra = argv[: argv.index("--")], argv[argv.index("--") + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rtl", required=True, type=pathlib.Path)
    ap.add_argument("--tb", required=True, type=pathlib.Path)
    ap.add_argument("-I", dest="include", action="append", default=[])
    ap.add_argument("--cwd", type=pathlib.Path, help="where the simulation runs (default: folder of the testbench)")
    ap.add_argument("-n", "--number", type=int, default=60)
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("--limit", type=float, default=900, help="seconds for the unchanged design")
    ap.add_argument("-o", "--output", type=pathlib.Path)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--define", action="append", default=[])
    args = ap.parse_args(argv)

    source = args.rtl.read_text()
    lines, masked_text = source.split("\n"), blank(source)
    masked = masked_text.split("\n")
    order = spread(sites(masked), args.seed)
    cwd = (args.cwd or args.tb.parent).resolve()
    work = pathlib.Path(tempfile.mkdtemp(prefix="mutate_"))
    includes = [f"-I{pathlib.Path(p).resolve()}" for p in [*args.include, args.tb.parent, args.rtl.parent]]
    flags = [f"-D{d}" for d in args.define]
    others = [str(pathlib.Path(p).resolve()) for p in extra]

    def compile_(tag, text):
        rtl, out = work / f"{tag}{args.rtl.suffix}", work / f"{tag}.vvp"
        rtl.write_text(text)
        r = subprocess.run(["iverilog", "-g2012", "-o", str(out), *includes, *flags, str(args.tb.resolve()), str(rtl), *others],
                           capture_output=True, text=True)
        return out if r.returncode == 0 else None, r.stderr

    def fingerprint(out):   # equal compiled code means the change had no effect
        text = re.sub(rb'"[^"\n]*\.s?v"|[A-Za-z]+_?0x[0-9a-f]+|0x[0-9a-f]+', b"", out.read_bytes())
        return hashlib.sha1(text).hexdigest()

    def simulate(out, limit):
        start, state = time.time(), {"late": False}
        p = subprocess.Popen(["nice", "-n", "10", "stdbuf", "-oL", "vvp", "-n", str(out)], cwd=cwd,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")

        def stop():
            state["late"] = True
            p.kill()
        timer = threading.Timer(limit, stop)
        timer.start()
        passed = failed = False
        for line in p.stdout:
            passed |= line.startswith("PASS")
            if BAD.search(line):
                failed = True
                p.kill()
                break
        p.stdout.close()
        rc = p.wait()
        timer.cancel()
        spent = time.time() - start
        if failed:
            return "fail", spent
        if state["late"]:
            return "timeout", spent
        if rc < 0:
            return "killed", spent      # stopped from outside: proves nothing
        return ("pass" if passed else "fail"), spent

    try:
        good, err = compile_("good", source)
        if not good:
            sys.stderr.write(err)
            sys.exit(2)
        verdict, base = simulate(good, args.limit)
        if verdict != "pass":
            print(f"the unchanged design does not pass: {verdict} after {base:.0f} s", file=sys.stderr)
            sys.exit(2)
        good_print = fingerprint(good)
        lock, pool, done = threading.Lock(), iter(enumerate(order)), []

        def one(j, fault):
            cls, i, a, b, new = fault
            changed = lines[:]
            changed[i] = lines[i][:a] + new + lines[i][b:]
            text = "\n".join(changed)
            tries = [text]
            if cls == "reset":      # give the register a power-up value, so that x alone doesn't reveal the fault
                reg = re.match(r"\s*([A-Za-z_]\w*)", masked[i][a:b])
                k = text.rfind("endmodule")
                if reg and k > 0:
                    tries.insert(0, f"{text[:k]}initial {reg[1]} = 0;\n{text[k:]}")
            out = next((o for t in tries if (o := compile_(f"m{j}", t)[0])), None)
            verdict = "invalid" if not out or fingerprint(out) == good_print else simulate(out, max(20, 3 * base + 10))[0]
            for f in work.glob(f"m{j}.*"):
                f.unlink()
            return {"class": cls, "line": i + 1, "was": lines[i].strip(), "now": changed[i].strip(),
                    "verdict": "invalid" if verdict == "killed" else verdict}

        def worker():
            while True:
                with lock:
                    if sum(r["verdict"] != "invalid" for r in done) + active[0] >= args.number:
                        return
                    item = next(pool, None)
                    if item is None:
                        return
                    active[0] += 1
                r = one(*item)
                with lock:
                    active[0] -= 1
                    done.append(r)

        active = [0]
        with ThreadPoolExecutor(args.jobs) as ex:
            for f in [ex.submit(worker) for _ in range(args.jobs)]:
                f.result()
    finally:
        shutil.rmtree(work, ignore_errors=True)

    valid = [r for r in done if r["verdict"] != "invalid"]
    alive = sorted((r for r in valid if r["verdict"] == "pass"), key=lambda r: r["line"])
    print(f"{len(valid)} faults, {len(valid) - len(alive)} caught, {len(alive)} survive "
          f"(unchanged design: {base:.1f} s, {len(order)} possible places)")
    for r in alive:
        print(f"  line {r['line']} [{r['class']}]  {r['was']}\n      ->  {r['now']}")
    if args.output:
        args.output.write_text(json.dumps({
            "rtl_sha1": hashlib.sha1(source.encode()).hexdigest(), "tb_sha1": hashlib.sha1(args.tb.read_bytes()).hexdigest(),
            "base_seconds": round(base, 1), "valid": len(valid), "caught": len(valid) - len(alive), "survivors": alive}, indent=1))
    sys.exit(1 if alive else 0)


if __name__ == "__main__":
    main()
