---
name: vtr-debug
description: Debug VTR/VPR (Verilog-to-Routing) problems - packer fatals ("Can not find any logic block that can implement molecule"), slow or apparently hung packing, router failures ("no possible path", congestion, routing-predictor aborts), RR-graph file and schema mismatches, unexpected critical-path hops, and reproducing archived runs. Use whenever a vpr_stdout.log, .net/.place/.route file, VPR arch XML or RR graph is being analyzed, even if the user only says "VPR failed", "packing takes hours", or "why is this path slow".
---

# VTR / VPR debugging

Techniques and gotchas for upstream VTR (verilog-to-routing). Function and option names
were checked against upstream `master` in December 2026; when one is missing in your tree,
search for its successor before concluding that the mechanism is gone. Read "Maintaining
this skill" at the end before adding anything.

## Ground rules

- **Discover, never assume, which tree and binary are involved.** The top of
  `vpr_stdout.log` prints the binary path, `Revision:`, `Compiled:`, build flags and
  the full command line. With several checkouts
  around, ask which tree to modify if code changes are needed and it is not stated.
- **Carry every option when reproducing.** Options such as `--flat_routing`,
  `--route_chan_width`, `--read_rr_graph` or a custom switch-block description change the
  RR graph; dropping one invalidates the repro. Copy the full command line from the log
  header, or the per-stage command files if the surrounding flow writes them.
- **VPR writes `vpr_stdout.log` into the CWD.** Run repros and RR-graph dumps from a
  scratch directory or you silently overwrite the run's log. (Artifacts regenerate
  byte-identically from the recorded command line if that happens.)
- **Artifacts are huge (100 MB to 1 GB).** Stream and grep `.net`/`.place`/`.route`/
  RR-graph XML; never load them whole. The BLIF is the smallest artifact and the best
  place to check an atom's model, port widths and connections (`grep` its `.subckt`).
- **Builds.** `make -j10` is fine. Never clobber a developer's `build/`: build in a
  worktree or with `make BUILD_DIR=build_agent`. Leave committing to
  the user unless asked.
- **Router debug logging is compile-time.** `--router_debug_*` options print nothing
  unless VTR was configured with `-DVTR_ENABLE_DEBUG_LOGGING=ON`
  (`make CMAKE_PARAMS="-DVTR_ENABLE_DEBUG_LOGGING=on" -j10`).

## Triage checklist

1. Find the first error/fatal in the log and classify it: pack, place, route
   (connectivity vs congestion), predictor abort, RR-graph build, or timing/QoR
   surprise. Jump to the matching section below.
2. Localize time: `grep -n 'took .* seconds' vpr_stdout.log`; for packing, read the
   `Starting Clustering` progress table (molecules processed vs clusters created).
3. Compare with any earlier completed run of the same design; check both headers'
   `Revision:`/`Compiled:` so you know which binary produced which.
4. A silent log is not a hang. Check `ps` and the previous run's stage time first.
5. Before proposing a fix, count how many nets/atoms share the same illegal pattern
   (small streaming script over BLIF/`.net`); VPR aborts on the first one only.

## Routing failures

**Classify first.**
- *Congestion*: many iterations, overused-node count stuck or oscillating. Channel
  width or placement. `--generate_rr_node_overuse_report on` writes
  `report_overused_nodes.rpt`.
- *Connectivity* (`no possible path`, usually iteration 1): the RR graph has no path
  between the endpoints. No router option, channel width or placement change can fix
  it; root-cause in the architecture and the packed netlist.

**Targeted tracing** (debug build): `--router_debug_net <net_id>` (ids appear in
messages as `net 'foo' (#4718)`), `--router_debug_sink_rr <rr_node_id>` (the failure
prints the sink's RR node id). Re-running the route stage on large designs is
expensive (the RR-graph build alone can take minutes and tens of GB), so do static
analysis first and use tracing for confirmation.

**Static connectivity analysis in the arch XML.** The failure names both endpoints
with full pb hierarchy and (x,y). Trace the source pin's fanout:
- pb_type `<interconnect>` (direct / mux / complete) gives intra-cluster reachability.
- `<fc>` and `<fc_override fc_val="0">` on tile ports give general-routing
  connectivity. An output pin with fc=0 whose only fanout is a `<direct>` in
  `<directlist>` can reach only the direct's counterpart tile at the given offset.
- Check which pb_types a blif model can map to at all; an atom may have exactly one
  legal packing location.
Then follow the failing net through BLIF (driver/sinks), `.net` (cluster), `.place`
(coordinates).

**Static RR-graph audit beats guessing about the router.** `--write_rr_graph <file>`
in an analysis-only re-run (pass the original `--net_file/--place_file/--route_file`
and every RR-affecting option) dumps a grep-able XML: attributes are alphabetical
(`<edge sink_node= src_node= switch_id=>`, `<node capacity= direction= id= type=>
<loc ... ptc=...>`), CHAN ptc is a per-tile sequence. Parse to CSR with numpy
(hundreds of thousands of nodes, millions of edges, about a minute) and BFS; a
reverse BFS from one IPIN gives the hop distance from every OPIN at once. Compare
the BFS optimum against the wires the router used before blaming the router.

## Routing-failure-predictor false aborts

`Routing aborted, the predicted iteration for a successful route (...) is too high`
is a prediction, not a routing failure. The predictor fits a line to log(overuse)
over the most recent half of the iterations and extrapolates to zero. While overuse
sits on a plateau (typical early on while `pres_fac` is still small) the slope is
about zero, so the estimate is `inf` or huge-but-finite, and the abort can fire as
soon as `min_history` iterations exist, even for designs that route a few iterations
later.

- Triage: if overuse dropped fast and then flattened at a few hundred nodes before
  the abort, rerun with `--routing_failure_predictor off` before believing
  "unroutable".
- Mitigation: `--routing_predictor_min_history N` delays the first
  estimate past the plateau. The principled fix is a fit-maturity gate (act on an
  estimate only once the fit window itself holds >= min_history samples): it is
  parameter-free and independent of `--max_router_iterations`, unlike a
  fraction-of-max floor, which breaks for small budgets such as channel-width binary
  search. Handle the `inf` and finite-over-threshold modes together; better window
  statistics cannot help because warm-up data is confidently non-converging, not
  noisy.

## Packer failures

- **Cluster legality assumes boundary pins reach general routing.** The legalizer
  only checks that a net with external sinks reaches a cluster boundary pin. Pins
  with fc=0 (direct/cascade only) pass and fail much later in routing with
  `no possible path`.
- **A molecule split can be unpackable by construction.** If a primitive's inputs
  are fed only from intra-cluster sources and/or its outputs have no cluster-output
  path, a molecule that leaves it alone can never pass detailed routing legality; it
  packs only if the seed slips through the first-pass `SKIP_INTRA_LB_ROUTE` strategy
  and its partner is attracted before the cluster closes. `--echo_file on` writes
  `pre_packing_molecules_and_patterns.echo`, which shows which molecule every atom
  landed in. `compare_pack_pattern` prefers more blocks, then lower base_cost, so an
  equal-size pattern with lower cost can win and orphan a primitive. The robust fix
  is arch-side: pack patterns that cover the whole chain.
- **Candidate starvation by the propose limit.** The greedy selector proposes at most
  `--pack_feasible_block_array_size` (default 30) candidates per stage per cluster,
  and failed proposals count. If >= 30 equal-or-higher-gain candidates that can never
  legally pack crowd the queue, the stage is burned, the queue is force-cleared, and
  lower-gain atoms that do belong are never proposed; they later seed their own
  broken cluster. Diagnose by instrumenting the pop in
  `get_next_candidate_for_cluster` filtered to the suspect cluster type; confirm with
  a larger array size. Filtered debug prints beat `--pack_verbosity`, which floods.
- **Constraints must fail in the candidate filter, not only in try_pack.** A
  guaranteed-to-fail candidate rejected in `try_pack_molecule` still burns a
  proposal slot and, under the full strategy, one intra-lb route attempt. Enforce the
  same rule in `is_molecule_compatible` so it is never proposed. Both points are
  load-bearing.
- **Failed candidates are remembered only when attraction groups exist**
  (`mol_failures`); otherwise `update_cluster_gain_stats_candidate_success` clears
  `feasible_blocks` and re-adds the same failing candidates after every success.
- **Name-keyed rules go stale when the arch renames primitives.** Any rule in code or
  scripts keyed on `blif_model` names silently stops firing after a rename. When an arch
  changes, list the names first:
  `grep -o 'blif_model=".subckt [^"]*"' arch.xml | sort -u`.
- **Option parsing gotcha:** `--target_ext_pin_util` takes a list and swallows a
  following flag; put other options before it.

## Slow or apparently hung packing

1. **Localize.** Stage `took` lines, then the clustering progress table: cluster count
   stuck at 1 or 2 while molecules crawl means one or two clusters (macro blocks
   filled by many single-atom molecules) eat all the time.
2. **Pack-only repro in a scratch dir.** Keep only `--pack` (drop `--place --route
   --analysis` and the `--net_file/--place_file/--route_file` options so outputs land
   in CWD); reference the run dir's arch, BLIF and
   other inputs by absolute path. `--pack_verbosity 3` shows per-molecule attempts.
3. **Timestamp and aggregate by outcome.**
   `stdbuf -oL vpr ... 2>&1 | awk '{print strftime("%H:%M:%S"), $0; fflush()}'`,
   then on the tail `sed 's/[0-9]\+/N/g' | sort | uniq -c` to find the repeating
   offender and its period. Signature of wrong-cluster candidates: the *first* macro
   cluster takes hours (foreign atoms rejected every few seconds, dozens of times
   each, while a `Seed:` line repeats) and the second identical cluster closes in
   seconds because those atoms are no longer candidates. Intrinsic routing cost would
   hit both equally.
4. **Read the packer's own summaries before adding prints**, and look at the distribution
   of the values behind them (`grep | sed | sort | uniq -c`), not only at the totals.
5. **Instrument when profilers are blocked.** Shared hosts often block `perf`
   (`perf_event_paranoid`) and gdb attach (`ptrace_scope`). A ~30-line temporary
   patch with RAII chrono scopes around the sections of the suspect function (for
   clustering, `ClusterLegalizer::try_pack_molecule`), printed once at exit,
   localizes the time in one run. Count events as well as seconds: "N attempts x mean
   cost" tells you whether to attack the count or the per-attempt cost.
6. **Intra-cluster routing dominates macro-heavy packing.** Every molecule added
   re-routes the whole cluster (`try_intra_lb_route`), so a big block filled by many
   small molecules is O(n^2) router work. Before optimizing code,
   measure the off-by-default `--cluster_router_hot_start on` and
   `--memoize_cluster_packings on`. When a profile shows many *failed* attempts, ask
   which were provably futile: a constraint that guarantees failure should fail fast
   in the packer, not be re-proven by the router.

## Timing surprises

- **Check what the pb graph allows before assuming a 0 ns hop.** When a pack pattern
  does not cover a primitive or mode, the only fan-in path to a pin may be a tile
  input pin. A "fused" LUT to FF connection then becomes an exit through an output
  pin, a loop through general routing and re-entry, even inside one cluster.
  Signature in `report_timing.setup.rpt`: OPIN, several CHANX/CHANY at the *same*
  (x,y), IPIN. No packer change can fix it; the fix is in synthesis (avoid that
  mapping) or in the arch (give the pin an internal path).
- **Same-tile loopback cost is set by Fc track subsets.** With one unidirectional
  segment type, no U-turns and turns only away from a wire's start, an OPIN reaches
  an IPIN of its own tile in one wire only if the two pins' Fc subsets share a
  track; otherwise it takes a detour of several wires. Which output pin an atom
  gets is decided intra-cluster (pin-to-port mapping; some modes hardwire the output
  pin), so the same logical connection can cost a different number of wires
  depending on the slot. Audit
  with the static RR-graph BFS above.
- Attribute a CPD delta to one mechanism (compare against a run with a different
  synthesis threshold or arch variant) before proposing changes.

## Reproducing an archived run

- `.net`/`.place` are tied to the arch by SHA256 digest (the mismatch error names both
  digests). `--verify_file_digests off` only helps for cosmetic arch edits;
  structural changes (renamed/removed pb ports) make the `.net` unloadable
  (`Unknown port X for pb Y`). Then re-run pack, place, route from the BLIF with the
  per-stage `.cmd` files; stages are deterministic for the same binary revision, arch
  and options, so knife-edge behaviour (predictor aborts) reproduces.
- Build the exact binary: `git worktree add <dir> <rev>` (from the log's `Revision:`),
  `git submodule update --init --recursive`, `make -j10 vpr`. Worktrees do not share
  submodule checkouts; an interrupted init leaves directories containing only `.git`,
  fixed with `git checkout -f HEAD -- .` inside the submodule.

## Binary RR graph from another VTR version

`Schema file ID mismatch` when reading `rr_graph.bin` means the capnp schema changed
between the VTR that wrote the file and the one reading it. Go through XML:

1. Diff the schema between the two revisions:
   `git diff <old>..<new> -- libs/librrgraph/src/io/rr_graph.xsd libs/libvtrcapnproto/`.
   If the lookahead schema changed too, router lookahead files are stale as well.
2. With the **old** VPR and a tiny BLIF (one `.names` is enough), read the binary and write
   `--write_rr_graph old.xml`.
3. Remove the `schema_file_id` attribute from the `<rr_graph>` root, and any attribute or
   element the new schema dropped.
4. With the **new** VPR, read the XML and write `rr_graph.bin` (the extension selects the
   format).
5. Verify by dumping old and new binaries to XML with their own VPR and diffing: only what
   the schema change touched may differ. Never compare the binaries; the same graph can be
   encoded to different bytes.

The XML is a few times the size of the binary, so check disk space first.

## File format cheat sheet

- `.net`: top-level clusters at one tab `\t<block name="..." instance="clb[N]">`;
  `name` is an atom/molecule name. Cluster-level ports are at exactly three tabs; a
  net name on a cluster *input* port means inter-cluster routing consumes it there;
  cluster *output* ports show internal connections (`x[i]->mux`), not net names.
  `open` = unused slot.
- `.place`: `block_name x y subblk` per line; header carries netlist and arch digests.
- Route failure messages: `SOURCE ... fan-out: N` is the RR SOURCE node's edge count;
  the sink is a `SINK` RR node with its own id; both usable with
  `--router_debug_sink_rr`.

## Maintaining this skill

When the user says "add this to the VTR debug skill" or a session uncovers a lesson:
- Write the **lesson, not the case**: symptom, mechanism, how to check, what fixes.
  One bullet per technique or gotcha.
- Leave out design names, run directories, node counts, timings and dates unless the fact
  is time-bound (a feature removal, a flag rename).
- Prefer a command or grep that reproduces the check over prose describing it.
- Keep facts about one device, one company's flow or one fork out of this file. Put them in
  a private companion skill.
- Keep this file under about 250 lines; move a section to a reference file when it grows.
