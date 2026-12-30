---
name: vtr-qor-ab
description: Fair, paired A/B comparison of QoR and runtime between two VTR/VPR builds or branches (e.g. master vs a feature branch) over regression tasks such as vtr_reg_qor_chain, titan_quick_qor, titan_other, or a custom task. Use whenever the user wants to prove a change causes no QoR difference, quantify a speedup or slowdown, benchmark two VPR binaries, or says "run the QoR suite on my branch" or "compare against master".
---

# Paired A/B QoR benchmarking for VTR

Goal: any QoR or runtime difference must be attributable to the code change, not to
machine load, stale builds or input drift. Deliverable: a per-circuit table plus a
short verdict.

`scripts/` holds three small helpers for the mechanical parts (work list, paired
runner, result diff). Skim them before use; run each with `-h`.

## Checklist

### 1. Isolate each side in its own worktree and build

`run_vtr_flow.py` resolves binaries relative to its own tree and `run_vtr_task` has no
binary-path override, so each worktree must contain its own build. Never benchmark
the developer's `build/` (it may be stale, and building there disturbs their work).

```
git fetch origin master:master
git worktree add <dir>/A_wt master
git worktree add --detach <dir>/B_wt <branch>    # --detach if the branch is checked out elsewhere
(cd <wt> && git submodule update --init --recursive && make -j<N>)
```

Verify freshness before trusting results: `git -C <wt> log -1` and the vpr binary
mtime. Tasks that synthesize (vtr_reg_qor_chain) also need parmys/yosys/ABC built in
both trees; Titan tasks start from BLIF (`-starting_stage vpr` comes from the config).

### 2. Identical inputs

Downloaded benchmarks (e.g. `vtr_flow/benchmarks/titan_blif/`) are untracked and
absent from fresh worktrees. Symlink the *files* from the main checkout into both
worktrees. The directories are tracked and non-empty, so `ln -sfn` onto a directory
drops the link inside it; link per file.

### 3. Generate the per-circuit scripts from the task's own config

Never hand-craft VPR command lines.

```
cd <wt> && python3 vtr_flow/scripts/run_vtr_task.py <task> -system scripts [-s <extra vpr args>]
```

This writes `run00N/<arch>/<circuit>/<params>/vtr_flow.sh` per circuit (absolute
paths, self-contained, with `VTR_RUNTIME_ESTIMATE_SECONDS` and
`VTR_MEMORY_ESTIMATE_BYTES` taken from golden results) without running anything.
Do not combine `-system scripts` with `-temp_dir`; the golden-results lookup breaks.

**Trap: VPR runs the analytical-placement flow when no stage option is given**
(`setup_vpr.cpp`). Task configs like titan_quick_qor pass none, so they silently run
AP. For a traditional comparison append `-s --pack --place --route --analysis`.
Verify by looking for `# Packing took` (traditional) vs `# Analytical Placement took`
(AP) in an output log. Do not grep the command line for flags: absence means AP, and
`--route` prefix-matches `--route_chan_width`.

### 4. Pair execution

The same circuit runs on both sides at the same time so both see the same machine
load. Never let side A run circuit X while side B runs circuit Y.

```
python3 <skill>/scripts/make_pairs.py <A_wt>/.../run00N <B_wt>/.../run00N -o pairs.tsv
bash    <skill>/scripts/run_pairs.sh pairs.tsv done.csv <slots>
```

- `make_pairs.py` matches circuits across the two run dirs and sorts them longest
  estimated runtime first, so a monster circuit does not dangle alone at the end.
- `run_pairs.sh` runs `<slots>` pairs concurrently; each flow is about one thread, so
  `slots = thread_budget / 2`. A pair doubles peak memory; check the estimate column.
- It records wall time, max RSS and exit code per side in `done.csv` and START/EXIT
  lines in `done.csv.log`, and is resumable: rerunning skips pairs already finished
  with rc=0 on both sides. Partial run dirs are safe to rerun (the flow overwrites
  its temp dir).

### 5. Run in tmux with a babysitter, never as a Claude Code background task

Background tasks die with the session. Follow the long-running-agents skill: campaign dir
under `~/agent_runs/<task>_<date>/`, the runner in a named detached tmux session, a
cheap babysitter agent watching `done.csv`, all state in files.

### 6. Compare

```
cd <wt> && python3 vtr_flow/scripts/run_vtr_task.py <task> -parse       # in both worktrees
python3 <skill>/scripts/compare_results.py <A_run>/parse_results.txt <B_run>/parse_results.txt --times done.csv
```

The script joins rows on (arch, circuit, script_params), lists the QoR columns that
differ per circuit, and prints geomean B/A ratios for the time and memory columns
(plus paired wall time from `done.csv`).

- **QoR** (critical path delay, routed wirelength, min channel width / routing area,
  cluster counts, pack stats): for a "no functional change" claim expect exact
  matches; VPR is deterministic for a fixed seed and binary. Every mismatch needs an
  explanation, even a tiny one.
- **Runtime** (pack/place/route times, paired wall time): paired execution makes them
  comparable, but treat per-circuit deltas under about 5% as noise; look for a
  consistent direction and quote the geomean.

### 7. Report

Per-circuit table (metric deltas, runtime ratio), count of exact QoR matches, geomean
speedup with the number of circuits, machine name, both revisions, and the flow
exercised (traditional vs AP). Quote numbers only from runs on one machine.

## Traps recap

- AP flow by default when no stage flags are given (step 3).
- Stale binaries: `run_vtr_task` runs whatever `build/vpr/vpr` exists in that tree.
- Untracked benchmark inputs missing from fresh worktrees.
- `-system scripts` together with `-temp_dir` crashes.
- Unpaired execution or mixed machines make runtime numbers meaningless.
