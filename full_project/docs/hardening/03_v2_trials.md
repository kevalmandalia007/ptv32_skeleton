# Trials for version 2 (29 Dec 2026, branch ptv32-lab)

**Result: with two changed settings (`DESIGN_REPAIR_MAX_SLEW_PCT` 50 -> 75, `PL_RESIZER_SETUP_SLACK_MARGIN` 5.0 -> 4.5) the slow edges at the SRAM inputs disappear and the chip gets smaller. That is ptv32-v2.**

A trial is the official flow up to the planned (global) routes, about 16 minutes, then a measurement with the real wire values. The cross-check: the trial of v1 predicts 51 slow edges, 2 cap, setup +1.41, hold +0.10; the real v1 has 51, 3, +1.67, +0.060. A real build has about 150 more cells than its trial.

## What was learned
1. **The technology LEF has half of the real wire capacitance** (0.92e-4 pF/um; measured in the SPEF of v1: 1.93e-4, the same for short and long wires). So all planning numbers of the tool are too good, which explains the 1.3-3.3 ns that the real layout always lost. Never judge a trial with the tool's own numbers.
2. Giving the tool the real values (`LAYERS_RC` plus `SIGNAL_WIRE_RC_LAYERS`; without the second one they are ignored) works, but costs about 2,700 cells: over 32K. Not used.
3. The slope margin acts almost only on the SRAM pins (limit 0.595 ns; ordinary cells 2.5 ns): 50 -> 51 slow edges, 65 -> 13, 70 -> 5, 75 -> 0. Cost about 450 cells, less setup margin gives them back.
4. **Hold was never thin: the +0.060 ns of v1 is after 0.25 ns of clock uncertainty that the flow subtracts.** More hold margin costs 400 (0.15) to 1,050 cells (0.20) and is not needed.
5. No effect: repairing slow edges after global routing, a second repair after the timing repair, a larger fanout limit (the cell library fixes it at 8).
6. A setup margin of 3 looked fine in the tool's own numbers (+2.5 ns) and would really have failed (-1.2 ns).

## All trials measured with the real wire values
Setup: slow corner, ns. Hold: worst corner, ns, after 0.25 ns uncertainty.

| Set | Trial | Changed settings | Cells | Setup | Hold | Slow edges (SRAM) | Cap |
|---|---|---|---|---|---|---|---|
| 2 | rc-h10-s2-r20 | RC=1 HOLD=0.1 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 31,254 | -1.24 | +0.10 | 129 (118) | 19 |
| 2 | rc-h15-s2-r20 | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 31,613 | -0.77 | +0.14 | 114 (111) | 19 |
| 2 | rc-h15-s2-r20-pp | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 PP=1 | 31,615 | -0.75 | +0.13 | 115 (109) | 19 |
| 2 | rc-h20-s2-r20 | RC=1 HOLD=0.2 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 32,136 | -0.74 | +0.19 | 118 (109) | 19 |
| 2 | rc-h15-s1-r20 | RC=1 HOLD=0.15 SETUP=1 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 31,667 | -1.57 | +0.13 | 120 (112) | 18 |
| 2 | old-h20-s3 | HOLD=0.2 SETUP=3 | 31,583 | -1.21 | +0.20 | 53 (53) | 1 |
| 2 | rc-h20-s1-r10 | RC=1 HOLD=0.2 SETUP=1 MAX_SLEW_PCT=10 MAX_CAP_PCT=10 | 32,145 | -1.57 | +0.20 | 117 (109) | 33 |
| 2 | rc-h15-s2-r20-dr | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 RUN_POST_GRT_DESIGN_REPAIR=true | 31,695 | -0.97 | +0.05 | 88 (86) | 0 |
| 2 | rc-h20-s2-r20-pp | RC=1 HOLD=0.2 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 PP=1 | 32,132 | -0.76 | +0.19 | 117 (107) | 19 |
| 2 | v1 | none | 31,630 | +1.41 | +0.10 | 51 (51) | 2 |
| 2 | rc-h15-s2-r40 | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=40 MAX_CAP_PCT=40 | 31,730 | -1.41 | +0.13 | 104 (99) | 3 |
| 2 | rc-h20-s1-r20-pp | RC=1 HOLD=0.2 SETUP=1 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 PP=1 | 32,136 | -1.58 | +0.20 | 118 (109) | 19 |
| 3 | old-h15-s5 | HOLD=0.15 SETUP=5 | 32,006 | +1.38 | +0.15 | 50 (46) | 2 |
| 3 | rc-h20-s2-r20 | RC=1 HOLD=0.2 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 34,709 | +1.12 | +0.20 | 100 (100) | 0 |
| 3 | old-h20-s45 | HOLD=0.2 SETUP=4.5 | 32,272 | +0.53 | +0.20 | 47 (46) | 1 |
| 3 | rc-h15-s2-r20 | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 34,272 | +1.12 | +0.15 | 100 (100) | 0 |
| 3 | old-h15-s45 | HOLD=0.15 SETUP=4.5 | 31,644 | +0.67 | +0.14 | 48 (48) | 1 |
| 3 | rc-h15-s2-r20-dr | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 RUN_POST_GRT_DESIGN_REPAIR=true | 34,293 | +1.12 | +0.11 | 99 (99) | 0 |
| 3 | rc-h15-s2-r20-pp | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 PP=1 | 34,278 | +1.13 | +0.14 | 101 (101) | 0 |
| 3 | rc-h15-s2-r5 | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=5 MAX_CAP_PCT=5 | 34,298 | +1.03 | +0.14 | 98 (98) | 1 |
| 3 | rc-h15-s1-r20 | RC=1 HOLD=0.15 SETUP=1 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 34,296 | +0.34 | +0.15 | 100 (100) | 0 |
| 3 | rc-h15-s3-r20 | RC=1 HOLD=0.15 SETUP=3 MAX_SLEW_PCT=20 MAX_CAP_PCT=20 | 34,414 | +1.99 | +0.15 | 98 (98) | 0 |
| 3 | rc-h15-s2-r40 | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=40 MAX_CAP_PCT=40 | 34,523 | +1.14 | +0.14 | 53 (53) | 0 |
| 4 | rc-h20-s3-r70-f20 | RC=1 HOLD=0.2 SETUP=3 MAX_SLEW_PCT=70 MAX_FANOUT=20 | 35,768 | +1.75 | +0.16 | 0 (0) | 0 |
| 4 | rc-h15-s2-r60-f20 | RC=1 HOLD=0.15 SETUP=2 MAX_SLEW_PCT=60 MAX_FANOUT=20 | 34,893 | +1.06 | +0.15 | 0 (0) | 0 |
| 4 | h20-s5-r65-f20 | HOLD=0.2 SETUP=5 MAX_SLEW_PCT=65 MAX_FANOUT=20 | 32,858 | +1.37 | +0.21 | 13 (13) | 2 |
| 4 | h20-s5-r75-f12 | HOLD=0.2 SETUP=5 MAX_SLEW_PCT=75 MAX_FANOUT=12 | 33,087 | +1.44 | +0.22 | 0 (0) | 2 |
| 4 | h20-s5-r85-f16 | HOLD=0.2 SETUP=5 MAX_SLEW_PCT=85 MAX_FANOUT=16 | 34,524 | +2.10 | +0.22 | 0 (0) | 2 |
| 4 | h20-s5-r75-f32 | HOLD=0.2 SETUP=5 MAX_SLEW_PCT=75 MAX_FANOUT=32 | 33,087 | +1.44 | +0.22 | 0 (0) | 2 |
| 4 | h15-s5-r75-f16 | HOLD=0.15 SETUP=5 MAX_SLEW_PCT=75 MAX_FANOUT=16 | 32,451 | +1.48 | +0.14 | 1 (1) | 2 |
| 4 | h15-s5-r75-f20 | HOLD=0.15 SETUP=5 MAX_SLEW_PCT=75 MAX_FANOUT=20 | 32,451 | +1.48 | +0.14 | 1 (1) | 2 |
| 5 | h10-s48-r75 | HOLD=0.1 SETUP=4.8 MAX_SLEW_PCT=75 MAX_CAP_PCT=50 | 31,822 | +1.66 | +0.11 | 0 (0) | 2 |
| 5 | h10-s5-r75 | HOLD=0.1 SETUP=5 MAX_SLEW_PCT=75 MAX_CAP_PCT=50 | 32,058 | +1.46 | +0.11 | 1 (1) | 2 |
| 5 | h12-s48-r70-c20 | HOLD=0.12 SETUP=4.8 MAX_SLEW_PCT=70 MAX_CAP_PCT=20 | 31,630 | +1.31 | +0.11 | 5 (5) | 41 |
| 5 | **h10-s45-r75 = v2** | HOLD=0.1 SETUP=4.5 MAX_SLEW_PCT=75 MAX_CAP_PCT=50 | 31,560 | +1.11 | +0.11 | 0 (0) | 1 |
| 5 | h10-s5-r70-c20 | HOLD=0.1 SETUP=5 MAX_SLEW_PCT=70 MAX_CAP_PCT=20 | 31,688 | +1.50 | +0.10 | 5 (5) | 42 |
| 5 | h10-s5-r65 | HOLD=0.1 SETUP=5 MAX_SLEW_PCT=65 MAX_CAP_PCT=50 | 31,813 | +1.39 | +0.11 | 15 (15) | 2 |
| 5 | h12-s45-r75 | HOLD=0.12 SETUP=4.5 MAX_SLEW_PCT=75 MAX_CAP_PCT=50 | 31,707 | +1.18 | +0.09 | 1 (1) | 1 |
| 5 | h10-s5-r75-c20 | HOLD=0.1 SETUP=5 MAX_SLEW_PCT=75 MAX_CAP_PCT=20 | 31,882 | +1.31 | +0.10 | 1 (1) | 42 |
| 5 | h10-s45-r70 | HOLD=0.1 SETUP=4.5 MAX_SLEW_PCT=70 MAX_CAP_PCT=50 | 31,403 | +0.98 | +0.10 | 5 (5) | 1 |
| 5 | h10-s5-r70 | HOLD=0.1 SETUP=5 MAX_SLEW_PCT=70 MAX_CAP_PCT=50 | 31,814 | +1.39 | -0.02 | 5 (5) | 2 |
| 5 | h10-s45-r75-c20 | HOLD=0.1 SETUP=4.5 MAX_SLEW_PCT=75 MAX_CAP_PCT=20 | 31,422 | +1.19 | +0.10 | 0 (0) | 41 |
| 5 | h10-s48-r70 | HOLD=0.1 SETUP=4.8 MAX_SLEW_PCT=70 MAX_CAP_PCT=50 | 31,657 | +1.41 | +0.09 | 5 (5) | 2 |

Set 1 (8 results: repair after routing, less setup margin) was measured with the tool's old wire model and is not comparable, so it is not in the table. In set 2 the "RC=1" values did not reach the repair step, because the planning layers were not named; set 3 repaired that. Stopped early, because the next set was started: base (set 1), dr-h20 (set 1), dr (set 1), h15-s5-r75 (set 4), h15-s5-r85 (set 4), h20-s5-r75-f16 (set 4), h20-s5-r75-f20 (set 4). Complete logs and the scripts: branch `ptv32-v2-complete`, full_project/results/v2_trials.

**The real v2 against its trial:** setup +1.12 (trial +1.11), hold +0.056 (+0.11), slow edges 0 (0), cap 1 (1), cells 31,689 (31,560 plus about 150).

## Make a trial
Branch `ptv32-lab`: write the variants into `.github/workflows/lab.yaml` (matrix, `KEY=VALUE`), push, read the line LABRESULT in each job log. Up to about 12 at once.
