---
name: testbench-quality
description: Judge and strengthen self-checking Verilog/SystemVerilog testbenches - an independent reference, coverage that is forced and counted, reset and handshake corner cases - and measure them with scripted single faults (mutation testing on Icarus Verilog). Use when writing or reviewing a testbench, when asked "is this design really verified", when a design passes but nobody knows what the test would catch, or before accepting generated RTL.
---

# Testbench quality for RTL

A PASS says nothing until you know what would have made it fail.

## 1. Before writing: the feature table

List every documented feature, limit, error and status output, and beside each the check
that would fail if it were wrong. An empty cell is a missing test or a promise to remove
from the header.

**Reference:** published vectors, an established library, or a model written from the
standard. Not a transcription of the RTL: the same mistake would be on both sides. A round
trip through your own inverse proves no convention. If a tolerance is needed, state it and
measure the margin.

## 2. Measure it

```
python3 scripts/mutate.py --rtl design.sv --tb tb_design.sv -n 60 -j 8 -o faults.json
```

It makes copies with one fault each and lists those that still pass. The testbench must
print `PASS` at the start of a line on success and `FAIL` or `ERROR` as soon as something is
wrong. Run it where the machine has room; each worker is one simulation.

For every survivor: strengthen the check, or write one line on why the change is
equivalent. `example/sync_fifo` has a weak and a strong testbench for the same FIFO.

The script can't find a missing feature, a rule that model and RTL both have wrong, or
faults in the timing between two events. Those need a reader, and faults made by hand.

## 3. What reviews keep finding

- **Reset:** only at the start, or always two clocks long. Test one clock, at every phase, in
  the clock of an accepted input, twice in a row. Check full results afterwards and not only
  silence. Check what must survive a reset with values other than the default.
- **Ranges:** every field with its top bit set, both ends, one past the end; the most negative
  value; saturation just below, at and beyond, for both signs; accumulators at the longest run.
- **Handshakes:** valid waiting for ready and the reverse, one-clock stalls in every stage,
  full and empty buffers, input in the last busy clock, results read in the clock of
  completion, data stable while stalled.
- **Status outputs:** `busy`, `done`, flags and counters compared on every clock or on the
  exact edge, not only waited for.
- **Rare events left to chance:** force them in a directed test, count them, and fail the run
  below a threshold.
- **Parameters:** each documented limit built once, unequal sizes, every generate branch of
  the default configuration, and at least one check at the default size.
- **Counts:** missing output must fail. So must a vector file that ends early.
- **Timeouts:** an exact bound where the header promises a latency; a loop that ticks while
  `elapsed <= limit` allows one clock too many.

## 4. Faults made by hand

- One cause at a time: in a condition with several terms, drop them one by one.
- Removing a register from reset needs a power-up value; otherwise the fault is caught only
  because of unknown values.
- Caught only by `x` is weak evidence. Look for a wrong defined value.
- Run a new test on the good design and on the fault. A fault that hangs needs a time limit,
  and a run stopped from outside counts as neither caught nor missed.
- "Equivalent" is a claim like any other: say why.

## 5. Keep it usable

The default run should take minutes. Put the long regression behind a plusarg and note its
measured time. Tie results to a hash of the files, and let header and notes claim only what
was run on that hash.
