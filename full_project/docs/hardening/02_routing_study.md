# Routing study, done in Claude's workspace (24 Dec 2026)

Tools: LibreLane 3.1.0rc1's own synthesis script (pyosys 0.72) + OpenROAD 2.0-12381 (conda litex-hub, Feb 2024; libs from conda-forge boost 1.73, qt 5.9, spdlog 1.9.2) with the exact PDK commit of the laptop run (e73adb40). Scripts and the v5 config: hardening/routing_study_bundle.txt. Local dir /home/claude/sweep.
Calibration on the failed v3 run: 40.4k cells (laptop 39.7k), HPWL 2.42 m (laptop 2.52 m). The older router counts layer capacity differently: compare rows with each other, not with the laptop's 133 %.

## Root cause (sharper than 01_run_log)
Horizontal wire 2.25 m vs vertical 0.90 m, but there is ONE horizontal signal layer (Metal3) and TWO vertical (Metal2, Metal4): Metal3 tracks 81 % full, Metal2+4 only 19 %. The old floorplan put an engine's two SRAMs side by side, making engines wide blocks. Synthesis for speed (DELAY 4) added ~10k buffers.

## v5 (repo commit da224a5, not yet on GitHub)
1. `SYNTH_STRATEGY AREA 0` (40.4k -> 30.4k cells at FILL=0; FILL=7: 32.8k).
2. One column per engine: lo macro bottom (FS, y 3.78), hi macro top (N, y 638.82), x = 273.12 / 677.76 / 1082.40 / 1352.16 (273.12 + n x 134.88 = on the 0.48 site grid and the 44.96 stripe pitch).
3. v3's Metal2 obstructions removed (wrong diagnosis; likely cause of DRT-0218). New: Metal4 obstruction over each SRAM.
4. CI: gds.yaml (FILL=7 + precheck), sweep.yaml (FILL=0 and 14).

| variant | size | M3 track fill | GRT M3 usage | M3 overflow |
|---|---|---|---|---|
| v3 (DELAY 4, old floorplan) | FILL 0 | 81 % | laptop 133 % | laptop 99,276 |
| v4 (AREA 0, old floorplan) | FILL 0, no CTS | 53 % | 70.5 % | 6,777 |
| columns, off-grid x | FILL 0, no CTS | 43 % | 59.5 % | 887 |
| columns at old x (273/543/813/1082) | FILL 7 + CTS + hold | 55 % | 73.5 % | 10,253 |
| **v5 columns** | FILL 0 + CTS + hold | - | 60.4 % | 2,256 |
| **v5 columns** | FILL 7 + CTS + hold | 49 % | 66.7 % | 2,145 |

## Detailed routing, v5 floorplan, FILL=0 with clock tree and hold buffers (2 h 7 min on 2 cores)
Violations per pass: 77,907 / 31,473 / 28,456 / 5,183 / 1,555 / 747 / 484 / 354 / 190 / 165 / 133 / 68 / **66**. (Laptop v2: 350-420k, then crash.) 64 of the 66 were Metal4 wires over the SRAMs; the Metal4 obstruction was added after this run. With it, global routing is unchanged (60.5 %) and detailed routing starts normally, but was not run to the end.

## Full-tool result (GitHub, 24 Dec, FIFO 4, no engine link): NOT routable yet
| build | commit | antenna repair | Metal3 | violations at pass 12 | after 64 passes | last count at 6 h (2nd or 3rd round) |
|---|---|---|---|---|---|---|
| FILL 7 | da224a5 | jumpers + diodes | 86.1 % | 725 | 254 | 276 (best 204) |
| FILL 7 | 1dbec8b | diodes only (211) | 86.1 % | 972 | 943 | 1,012 |
| FILL 0 | 1dbec8b | diodes only | 84.7 % | 590 | 393 | 738 |
| FILL 14 | 1dbec8b | diodes only | 87.7 % | 1,041 | 644 | 1,212 |

- Each round is up to 64 passes; antenna repair then restarts routing. ~2 h to pass 12, 4 h for a full round.
- Last pass, by layer: shorts are mostly on Metal4 (FILL 0: 383 of 738), then Metal3, then Metal2.
- The workspace router (older) reached 66 at FILL 0 WITHOUT the Metal4 block, of which 64 were wires running over the top SRAMs. The Metal4 block may only have pushed those wires elsewhere. Unproven; experiments f*-block vs f*-open decide it.
- Same commit pair suggests diode-only repair makes FILL 7 worse (943 vs 254). One sample.
- Consequence: the "Metal3 <= 90 %" gate is not sufficient.

### CORRECTION: error in the workspace model (found 24 Dec, 21:20)
`place_cell -orient MX -origin {x 3.78}` put the four BOTTOM SRAMs at y = -60.58, OFF the die, in every workspace run before this line (all tables below and in design/engine-router.md; the "66 violations" run too). Those absolute numbers are too optimistic. GitHub builds were always correct. Fixed: macros_v5.tcl (origin y 68.14) + pnr2.tcl (10 um halo, like LibreLane). Always check macro boxes with incell.tcl.
Engine link re-checked on the corrected model, FILL 0, strips sealed: link + FIFO 2 = Metal3 65.8 %, overflow 5,419; no link + FIFO 4 = 69.1 %, 7,430. Real tool: 78.9 % / 7,048 vs 84.7 % / 9,651. D49/D50 stand. The crossbar and first-router variants were NOT re-run.

### Round 1 (routing-lab, engine link + 2-word FIFOs, 14 passes): where the violations are
| build | Metal3 / overflow | violations, pass 14 |
|---|---|---|
| f0-block | 78.9 % / 7,048 | **184** |
| f0-open | 78.9 % / 7,048 | 285 |
| f7-block-diodes | 84.5 % / 9,563 | 404 |
| f7-block | 84.5 % / 9,563 | 445 |
| f7-open | 84.5 % / 9,563 | 622 |
| f7-open-d52 | 83.4 % / 8,466 | 1,014 |
| f7-open-halo20 | 82.5 % / 8,337 | 987 |
| f14-open | 83.6 % / 5,085 | 258 |

- **The open core is almost clean (0-35 violations in every build).** Nearly all the rest are over the SRAMs, in the strips between the SRAMs and the die edge (y 0-3.78 and 703-710), or right at the SRAMs: wires cross the SRAMs on Metal4 to use the free Metal3 tracks in those dead-end strips. No cell and no I/O pin is there (I/O pins are at x 29-191).
- Metal4 block helps (184 vs 285, 445 vs 622) but the strips stay attractive. Diode-only antenna repair is not worse (404 vs 445): the 943-vs-254 difference between the full builds was not caused by it, or not reproducibly.
- Lower density and a bigger halo did not help.

### Round 2 (pushed 21:29): sealing the SRAM bands. FAILED, made it worse
Metal2/3/4 blocked over the SRAMs and strips except 1.2 um at the pin edge (`scripts/variant.py` key SEAL).
| build | Metal3 | violations, pass 14 | pass 30 | after antenna repair + 30 passes |
|---|---|---|---|---|
| f0-seal | 79.7 % | 2,142 (184 unsealed) | 1,582 | 2,721 |
| f14-seal | 84.1 % | 1,299 (258 with Metal4 open) | 1,084 | 2,081 |
| f7-seal-d54 | 83.9 % | 2,226 | 1,894 | 3,445 |
| f7-seal34 | 85.3 % | 1,484 | 1,370 | 2,545 |

(f7-seal and f7-seal-d66 were still running at 00:20.) Wires still cross the SRAMs with nothing to gain, so "attractive strips" was not the root cause.

### Likely root cause (25 Dec, 00:25; workspace evidence only, round 3 must confirm it in detailed routing)
The global router keeps back 30 % of every layer (`GRT_ADJUSTMENT` 0.3, LibreLane default). With that reserve the Metal3 budget is overfull (overflow 7,000-10,000). `GRT_ALLOW_CONGESTION` lets it dump the excess anywhere, including over the SRAMs, where the real capacity is zero. The detailed router cannot repair that. The open core routes cleanly, so the reserve is larger than needed.
Workspace test (link, FILL 0, corrected model): reserve 0.3 -> overflow 4,934, 46 nets in the strips; **0.2 -> overflow 0, 9 nets; 0.1 -> overflow 0, 6 nets**.
New gate for every run: global-routing overflow = 0, not "Metal3 <= 90 %".

**Independent confirmation (web, 25 Dec):** public repos on the same process hit the same wall. wirelingo (josusanmartin): GRT_ADJUSTMENT 0.10 made its RTL routable, signoff clean. as5161/tt-polyglot PR 1: only run detailed routing at overflow <= ~50 (15-46 cleared). Parthiv191/JS-ASIC PR 108: 0.10 -> 0.05 for the last 6 tracks. HERMES and timed-lane-engine dropped from 4 to 3 engines/lanes at 97-132 % Metal3. TopMetal1 for signals: refused by Tiny Tapeout (tt-support-tools PR 200). Cite these in the write-up if the idea is described.

**Confirmed in the real tool, plan stage only (branch routing-gate, 14 builds of ~10 min, link included):**
| size (instances) | reserve 5 % | 10 % | 15 % | 20 % | 30 % |
|---|---|---|---|---|---|
| FILL 0 (36.0k) | - | 0 | - | 1,182 | 7,048 (M3) |
| FILL 7 (39.4k) | 0 | 0 | 116 | 2,275 | 9,563 (M3) |
| FILL 14 (42.3k) | 0 | 0 | 0 | - | 5,085 (M3) |
| FILL 21 (45.8k) | 0 | 0 | - | - | - |
| FILL 28 (49.0k) | 0 | 0 | - | - | - |

Total overflow; Metal3 use at 10 %: 58-64 %. Setup slack before routing ~ +6.2 ns, hold +0.25 ns (typical metrics, not signoff). FILL logic is local, so FILL 28 says the area fits, not that 28 units of cross-chip logic would.
**Workflow from now on: push to `routing-gate` first (10-15 min); full build only when overflow is ~0.**
main (25 Dec, ~01:00) = GRT_ADJUSTMENT 0.1 + engine link, FILL 7; builds: gds + precheck, FILL 14, FILL 28.

### RESULT (25 Dec, 05:15): full-size design routes and passes all physical checks
| build | planned overflow | detailed-routing violations (end of first round) |
|---|---|---|
| f0-adj10 | 0 | **0** |
| f7-adj10 (= main's setting) | 0 | **0** |
| f14-adj15 (twice) | 0 | **0** |
| harden (14) on main, adj10 | 0 | **0** |
| f7-adj15 | 116 | 11, stuck |
| f0-adj20 | 1,182 | 20, stuck |
| f7-adj20 | 2,275 | 14, stuck |
| f7-adj25 | - | 49, stuck |

Rule at that time, 5 of 5 / 4 of 4: overflow 0 converges, any overflow stalls (**overstated, see "Timing round" below**). f14-adj15 with the LEF fix: routing 0, LVS 0, antenna 0, power connected, hold +0.08 ns. **Only failure: setup in the slow corner, -4.1 ns (48 MHz).** Also 181 max-slew and 60 max-cap warnings (not blocking).

**Timing fix (gate runs, FILL 7, slow corner after global routing):** default -> not repaired; PNR_CORNERS=slow -0.52 ns; + setup margin 1.0 -0.15; **+ PL_TIMING_DRIVEN +1.42 ns, overflow 0, 43.8k instances**; AREA 2 -0.75; DELAY 1 -1.19; DELAY 3 -1.92 (overflow 16); DELAY 4 +1.7 but larger. Several corners need `"OpenROAD.STAMidPNR*": null` in substituting_steps (STA-0103).
main (05:15) = reserve 0.1 + engine link + LEF fix + all corners + timing-driven placement.

### Timing round (25 Dec, 05:05-08:32)
Builds with all-corner repair + timing-driven placement (all: routing 0, LVS 0, hold pass; ~2 h 10 min each):
| build | slow-corner setup | fmax | antenna |
|---|---|---|---|
| main gds, FILL 7, reserve 10 % | -1.92 ns | 53.8 MHz | 0 |
| f0-all-td | -1.26 ns | 55.8 MHz | 0 |
| f7-all-td-s1 (margin 0.8) | -1.29 ns | 55.7 MHz | 2 |
| f7-all-td-adj05 (reserve 5 %) | -0.92 ns | 56.9 MHz | 0 |
| f7-slow-td | -1.92 ns | 53.8 MHz | 0 |

- main gds therefore did not reach the precheck.
- **Overflow 0 is necessary, not sufficient:** the previous main gds (commit 697cfbb, FILL 7, 10 %, NOT timing-driven) and harden (28) planned 0 overflow but stalled at 23 and 8-29 violations until the 6 h limit. All timing-driven FILL 7 builds converged.
- Signoff slack is 2.7-3.3 ns worse than the estimate after global routing. Aim for >= +3.5 ns there.
- Slow paths found and removed in the RTL, all "area-mode ripple chains": (1) timer == 0 from 32 bits every clock -> registered flag; (2) next-PC logic in front of the SRAM write enable (memory owner chosen by address bit 6) -> chosen by the registered run bit, engine starts one clock later; (3) ALU `a + b` ripple, 6.5 ns -> Sklansky prefix adder, +125 cells for 4 engines; (4) bit mask `(1 << n) - 1` -> shift only. (1), (3), (4) proven equivalent with SAT.
- Workspace timing loop (scripts/local/loop.sh in the repo, 4 min) matches the GitHub estimate (1.65 vs 1.68 ns). Estimated slack: 1.65 -> 3.2-3.6 ns after (3). DELAY 0 synthesis 3.96, DELAY 3 3.80, AREA 3 3.52, AREA 2 2.90. keep_hierarchy on the adder: worse (1.26).
- main since 08:16 (17a6dff): these RTL fixes, reserve 5 %, setup margin 5 ns, AREA 0. Quick check: overflow 0, slow corner +3.25 ns. DELAY 0 variant: +3.70 ns, overflow 0 at 5 % (but 214 at 10 %).

### RESULT of the faster RTL (25 Dec, 10:50)
| build (FILL 7, all corners, AREA 0, setup margin 5) | routing | setup, slow corner | hold | slew / cap warnings | flow |
|---|---|---|---|---|---|
| main gds 17a6dff, reserve 5 % | 0 | **+1.98 ns (68.1 MHz)** | **-0.002 ns** | 184 / 51 | fail (hold) |
| a0-adj10, reserve 10 % | 0 | +1.64 ns (66.5 MHz) | +0.099 | 197 / 47 | **PASS** |
| a0-adj05-slew (repair margin 50 %) | 0 | +1.27 ns (65.0 MHz) | +0.092 | 68 / 3 | **PASS** |

LVS 0 and antenna 0 in all three. The loss from estimate to signoff was only ~1.3 ns this time. DELAY 0 variants were slower to route (still running).
**GATE CLOSED (25 Dec, 14:00): main 0690178 passed the official gds AND precheck jobs (run 51731169177).** FILL 7, 102,628 instances, routing 0, LVS 0, antenna 0, setup +1.63 ns slow corner (66.5 MHz), hold +0.083 ns, 60 slew / 1 cap warnings, logic utilisation 55 %. Build 2 h 57 min, precheck ~11 min. **0690178 is the known-good baseline: go back to it if a later change breaks the flow.** hold-margin (890f9be) also passes gds + precheck: setup +1.08 ns (64.2 MHz), hold +0.173 ns, 50 slew / 0 cap warnings, utilisation 58 %: use it if hold gets tight. harden (28) (4x the filler, gds build only, no precheck) passes too: utilisation 71 %, setup +1.34 ns (65.2 MHz), hold +0.065 ns.
10:53: main (0690178) = the a0-adj05-slew settings, for the official gds + precheck; branch `hold-margin` = the same with PL_RESIZER_HOLD_SLACK_MARGIN 0.2, as insurance.

### Round 3 (pushed 25 Dec, 00:26, up to 30 passes, 1 antenna repair round, then signoff if clean)
f0-adj20, f0-adj10, f7-adj25, f7-adj20, f7-adj15, f7-adj10, f7-adj15-seal, f14-adj15 (adjNN = reserve in %; Metal4 block kept). `scripts/guidestat.py` prints the nets planned over the SRAMs.

## Timing (pre-signoff, no setup repair)
Worst setup slack -0.35 ns (FILL 0) and -0.54 ns (FILL 7), slow corner included; worst path starts at an SRAM output. LibreLane's setup repair has not been applied. Watch this in CI.

## Not proven yet
Detailed routing at FILL=7; Metal4 fix to 0 violations; LVS, SRAM power (irdrop), antenna, signoff timing, precheck. All need the full LibreLane run (GitHub Actions or laptop).

## Rules for the real RTL
- Keep each engine's logic local to its column; cross-engine buses are the expensive wires (Metal3).
- Check the planned overflow first (must be 0); area is not the limit.
- The SRAM output takes 5.1-5.4 ns (slow corner) of the 16.67 ns: nothing that starts at an instruction bit may contain a 32-bit ripple. Use registered zero flags for timer, delay and counters, the prefix adder (add32) in the ALU, and no `- 1` in masks.
- Never gate SRAM address / write enable with the next PC of another engine; use registered run / owner bits.
- With area-driven synthesis every plain `+`, `-`, `==` on late signals becomes a ripple: check with scripts/local/loop.sh.
