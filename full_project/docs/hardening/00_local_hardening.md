# Skeleton hardening — local run package (20 Dec 2026)

Purpose: first place-and-route of the PTV-32 v1.1 floorplan on IHP SG13CMOS5L 8x4 at 60 MHz, with the real 8 SRAM
macros and placeholder logic of the real size. Decides area, routability, timing, SRAM power hookup and precheck
before engine RTL is written. Status: package ready, **run pending on Keval's laptop** (Kubuntu 26.04).

Code: `hardening/skeleton_bundle.txt` (all repo files; split on `=== FILE: path ===`). Instructions: RUNBOOK.md inside it.
One command: `./scripts/harden.sh all` → `results/fill0/summary.txt`, `results/fill7/summary.txt`.

## Constraint check (problem statement + TT, re-validated 20 Dec)

| item | value used | source |
|---|---|---|
| tiles | 8x4 | AR-01 |
| die | **1724.16 × 710.64 µm = 1.225 mm²** (tt/tech/ihp-sg13cmos5l/tile_sizes.yaml) | TT tools — replaces the ~1617×620 / ~1.0 mm² planning figure |
| tile pins | 43 pins on the top edge, x 29.76–191.04 µm (top-left) | TT DEF template |
| clock | 60 MHz, CLOCK_PERIOD 16.667 ns | CK rules |
| flow | LibreLane 3.1.0rc1, tt-gds-action@ttihp27a, precheck@ttihp27a (PDK e73adb40…) | FL-07, TT CI |
| SRAM | 8 × RM_IHPSG13_1P_64x16_c2 (236.8 × 64.36 µm), ExtendPowerStripes plugin, LVS + irdrop checked | AR-09, AR-10 |
| A_DLY | **tied high** (TT SRAM example: "must be tied high") — closes the open item | IHP/TT |

## New area verdict (from the die size)

Usable = (core ≈ 1,208k − macros 122k) × 0.6 ≈ **652k µm²**; team gate 75 % ≈ 489k.
Logic 368k (FIFO depth 2) … 408k (full v1.1) = **56–63 %** → under the gate with margin. The "FIFO depth 2" lever is
no longer needed for area; keep it as a timing/routing lever. To be confirmed by the run.

## Floorplan in the package

Bottom row FS y=3.78, top row N y=638.82; x = 273.12 / 542.88 / 812.64 / 1082.40 (= 3.36 + n·11.24, every macro on the
SRAM column grid). PDN_VPITCH 44.96, PDN_VWIDTH 2.1, PDN_VSPACING 3.52, PDN_VOFFSET 6.15 → 5 VPWR stripes on VDD! columns
per macro (checked). Macro pins face the central logic band; avoids the top-left I/O pins. Engine e0/e1 SRAMs bottom,
e2/e3 top → the SRAM DOUT → next-PC → ADDR path spans up to ~570 µm: this is the timing path to watch.

## Pre-layout synthesis of the skeleton (Yosys, IHP slow lib, macros excluded)

| FILL | area µm² | cells | flops |
|---|---|---|---|
| 0 | 367,516 | 25,151 | 2,725 |
| 14 | 444,781 | 28,815 | — |
FILL=7 ≈ 406k ≈ full v1.1 estimate. Cells stay under the ~32K guideline before CTS/buffers.

## Pass gates (scripts/report.py)

logic < 75 % of usable; setup and hold WNS ≥ 0 (slow-corner-only failure = CHECK); route DRC, LVS, KLayout DRC = 0;
ExtendPowerStripes ran; irdrop.rpt shows no unconnected VPWR/VGND; precheck clean.

## Checks done in Claude's workspace

Yosys synthesis (numbers above), Verilator lint (0 errors, 24 UNUSEDSIGNAL warnings — not fatal in LibreLane),
`tt_tool --create-user-config` (die 0 0 1724.16 710.64 picked up) and `--check-docs` PASS, report.py tested on mock metrics.

## Not done here

Could not run in Claude's workspace: ghcr.io (LibreLane container) is blocked by its network allowlist.
GL test removed from the workflow (skeleton is not functional); restore with the real RTL.
Top module must be renamed `tt_um_<github-username>_…` before any GitHub/precheck submission.
