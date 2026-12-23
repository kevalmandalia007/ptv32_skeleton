# PTV-32 skeleton — hardening test for the Jane Street Protocol Emulator ASIC

Tiny Tapeout project (IHP SG13CMOS5L, 8x4 tiles, 60 MHz) with the **real floorplan and size** of the
PTV-32 v1.1 design but placeholder logic. It answers one question before the real RTL is written:
*does this fit, route, close timing and pass precheck?*

**Start here: [RUNBOOK.md](RUNBOOK.md)** — `./scripts/harden.sh all` does everything.

| file | what |
|---|---|
| `src/project.v` | top `tt_um_ptv32_skeleton`: pad sync, SPI host link, 4 engines, 8 SRAM macros + neighbour borrow, time base, 2 CRC, flags, pin-owner mux, `FILL` area pad |
| `src/ptv_engine_skel.v` | one engine: regs X/Y/Z/W, OSR/ISR, timer, counters, 4x32 FIFOs, approximate decode |
| `src/ptv_dp.v`, `src/ptv_comb.v` | real v1.1 datapath, next-PC/condition, rotator, pin window |
| `src/ptv_filler.v` | `FILL` lanes of LFSR+adder (~5.5k µm² each) to reach the full v1.1 area |
| `src/sram_bb.v` | black box for `RM_IHPSG13_1P_64x16_c2` (A_DLY tied high, as IHP requires) |
| `src/config.json` | LibreLane config: 8 macro placements, SRAM PDN hookup, 16.667 ns clock |
| `src/pdn_cfg.tcl`, `librelane_plugin_sram_pdn.py`, `odb_stripes.py` | SRAM power-stripe plugin from TinyTapeout/ttihp-cmos5l-sram-example (Apache-2.0, see LICENSE) |
| `scripts/harden.sh` | setup / run N / precheck N / all |
| `scripts/report.py` | grades a run: utilisation, timing, DRC/LVS, SRAM power |

## Floorplan (v5, 24 Dec 2026)

Die 1724.16 x 710.64 um, I/O pins along the top-left edge. **One vertical column per engine**: `sram_eN_lo` at the bottom
(FS, y=3.78), `sram_eN_hi` at the top (N, y=638.82), x = 273.12 / 677.76 / 1082.40 / 1352.16. All four x values sit on
the 0.48 um site grid and on the 44.96 um power-stripe pitch.

Why columns: this shuttle gives one horizontal signal layer (Metal3) and two vertical ones (Metal2, Metal4). The first
floorplan made each engine a wide block, needed 133 % of the Metal3 capacity and did not route.

## CI

| workflow | size | purpose |
|---|---|---|
| `gds` | FILL=7 (full v1.1 size) | official Tiny Tapeout build + precheck |
| `sweep` | FILL=0 and FILL=14 | lower bound and headroom, same tools, logs + graded summary |

Not functional RTL: area, timing and routing test only.
