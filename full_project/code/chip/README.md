# PTV-32 full chip: FROZEN 28 Dec 2026 (build 3 + final review, D78-D80)

**Done: the real Tiny Tapeout top level exists, equals the simulator on every clock, and runs four protocols at once through one host, as RTL and as gate netlist.** **Two layouts of this same Verilog passed the official flow, the precheck and 16 of 16 tests on the final netlist: version 1 (28 Dec) and version 2 (29 Dec, the best so far). Their numbers, branches and files: design/versions.md.** **All 134 catalogue protocols have run on it behind the four host wires (USB low speed only as single packets; conditions: design/final-review.md).** One host file changed: the two-gate fix D75. Not done: FPGA, anything on hardware. On GitHub: one branch per version (`ptv32-v1`, `ptv32-v2`) and one archive per version (`ptv32-v1-complete`, `ptv32-v2-complete`).
Code: `chip/chip_bundle.txt` (on top of the engine and host bundles). Decisions D74-D80.
**Freeze rule:** rtl/, host/rtl/, chip/rtl/ and isa/ change only with a DECISIONS.md entry and a clean run of everything under "Rebuild" below. Only the official layout run (timing, hold, DRC) may reopen it. sha256: FREEZE.txt in the bundle (`chip/FREEZE.txt`).

## What is new
| File | Job |
|---|---|
| chip/rtl/project.v | top `tt_um_kevalmandalia007_ptv32`: ptv_core + eight SRAM macros, names as in the proven floorplan |
| chip/sim/chipsim.py | **simulator of the whole chip**, pads in, pads out, from reset: synchronisers, filter, host link, borrowed memories, four engines. Written from the specs, not from the RTL. Can also serve as a stand-in chip for the RP2350 software |
| chip/sim/lock.py | random programs + a host that also misbehaves, RTL against chipsim on every clock |
| chip/sim/lockhost.py | the 57 protocol tests on the real top, with the same comparison |
| chip/sim/multi.py | several protocols at once |
| chip/sim/catalogue.py | 88 catalogue protocols, one by one, against Python models of the partner; programs/generic.txt holds the programs |
| chip/sim/coverage.py | writes the table of all 134 (design/final-review.md) |
| chip/repo/ + make_repo.sh | info.yaml, docs/info.md, README, cocotb tests, workflows; the script adds RTL and floorplan |
| chip/syn/ | layout study with setup and hold repair in two corners; LibreLane's own synthesis script |

## Results
| Check | Result |
|---|---|
| Lock-step, random (plain and clock-gated RTL) | 5.6 M chip clocks = 22 M engine clocks on the final test bench: all pads, flags, time base, engine states, memories equal. After the D75 fix again 17.2 M engine clocks without any exception |
| Lock-step, 57 protocol tests | 11.8 M chip clocks equal. 53 pass, 1 N/A, 3 fail (sd, quadrature, dvp): these tests expect a host without delay; catalogue 47, 97, 134 replace them |
| Lock-step, catalogue tests | 88 of 88 pass, 12.9 M chip clocks equal |
| Planted bugs in wiring, pads, memory ports, bus, reset, top | 24 of 25 found. The 25th (interrupt in the clock of a STATUS read) is for host/sim/lockstep.py, which hits that case on purpose |
| Several protocols at once, one host | 5 of 5 mixes, also with a host that pauses up to 5 us (below) |
| cocotb with IHP's SRAM model, unknown values at power-up | 16 of 16 on the RTL, 16 of 16 on the gate netlist (Icarus 13 and cell models of the official job) |
| Netlist after placement, clock tree and hold repair | identify + UART pass |
| Filter on, slow rising edges (6 and 18 clocks) | i2c, ps2, swd pass; filter: also ws2812, gateway, uart |

| Mix (four engines, UART 460,800 baud without gaps) | |
|---|---|
| the_three_required | UART + I2C controller 400 kHz (filter on) + SPI controller + WS2812 |
| target_roles | UART + I2C target + SPI target 4 MHz + clock-exact pulse train |
| debug_probe | UART + JTAG probe + SWD probe + CAN sender 1 Mbit/s |
| two_long_programs | CAN receiver (87 words) + JTAG device (73 words), each with a borrowed memory |
| stretch_goals | 10BASE-T sender (borrowed memory) + USB low speed + UART |

**The host link sets the limit of a mix, not the engines:** a lone word costs about 340 clocks (5.7 us) with header and polling. 921,600 baud worked in 4 of the 5 mixes; the SPI target then lost data. Rules for the RP2350 software (D77): serve waiting RX words first, most urgent engine first; one word per turn while others wait; pack 4 bytes per word when a bus cannot wait.

## Layout study (workspace tools, estimates from before the official run; official numbers of each version: design/versions.md)
| | Value |
|---|---|
| Synthesis, LibreLane's own script | 359,714 um2, 84 clock gates kept |
| **Placed, clock tree, setup and hold repaired, SRAMs** | **29,293 cells**, 458,463 um2; with pessimistic wires and 5 % derate 29,581 |
| Setup, slow corner 1.08 V 125 C, 60 MHz, global routes | **+4.2 ns**, pessimistic +3.4 (target 3.5; real layout loses 1.3-3.3 more) |
| Hold, fast corner 1.32 V -40 C, after repair | +0.10 ns placed, **+0.06 ns with global routes** in both runs. This is after 0.25 ns of clock uncertainty, so not tight |
| Planned routing overflow | **0**; Metal3 39 % |
The 33.2K cells of the first version came from my script: it forbade the delay cells that the official flow uses for hold. pnr.tcl now repairs hold with the official arguments (options SLEW, DERATE, FAN, DLY).

## Constraints: competition and Tiny Tapeout (rules re-read 28 Dec)
| Rule | State |
|---|---|
| 8x4 tiles, one top `tt_um_...`, exact ports, `yaml_version` 6, every source listed, all pins named | OK, checked with tt_tool.py (create-user-config, check-docs); pin names of MOSI / CS corrected |
| Reprogrammable, no fixed protocol block | OK, four equal engines |
| About 32K cells | OK but full: 24.1K synthesised, **31,782 (v1) and 31,689 (v2) before fill in the official layouts** (estimate was 29.3K); 70 % of the 652k um2 the team counts as usable (own gate 75 %) |
| 60 MHz, 1.2 V core, 3.3 V pads, 66 MHz output limit | OK: 66.7 MHz (v1) and 64.3 MHz (v2) in the slowest corner of the official layouts; outputs change at most once per clock |
| Flops not 0 at power-up, reset by rst_n | OK: every flop reset, simulated from unknown values |
| State lost when deselected | OK: the host loads everything, 0.55 ms for all memories |
| Only the Tiny Tapeout flow, precheck | flow unchanged; **both versions pass gds and precheck** |
| SRAM: ExtendPowerStripes, do not only edit the LEF | OK: the step is used. Our LEF copy drops 16 obstruction boxes that the GDS does not have; LVS and power check passed with the real chip. Mention it in the write-up |
| Clock-gate cell | the PDK lists `lgcp_1` as "not to be chosen by the tools". We place it in the RTL: LibreLane's synthesis keeps it, the foundry rule deck finds 0 violations. Way back: build without `PTV_ICG`, about 10 % more area (D76) |
| Tests, docs, public repo, licence | tests and data sheet ready; write-up, assembler command, examples per protocol: builds 5-6 |
| Submission form | the competition page now says it was sent by e-mail to those who signed up |

## Limits, honestly
- Pad and wire delays are not simulated (static timing covers them).
- The host is a model of the RP2350; its PIO program does not exist yet.
- The peers in the mixes are our own programs in the simulator (USB: an independent sampler); interoperability with real devices is open.

## Rebuild (rehearsed from an empty folder)
1. Bundles: `engine/engine_v13_bundle.txt`, `host/host_bundle.txt`, `chip/chip_bundle.txt` and `isa_final/unpack.py`. If the project is mounted they are in /mnt/project (`/` in a name becomes `_`); do not read them into the chat.
2. `python3 unpack.py /home/claude/ptv ENGINE HOST CHIP; cd /home/claude/ptv; bash setup_tools.sh all; bash chip/setup.sh`
3. `sim/build.sh; chip/sim/build.sh; . /home/claude/ve/bin/activate`

| What | Command (in /home/claude/ptv/chip) |
|---|---|
| Random lock-step | `pypy3 sim/lock.py SEED SECONDS [LIB]`; clock-gated: `OUT=/tmp/g EXTRA="-DPTV_ICG -DSIM" sim/build.sh`, then LIB = /tmp/g/liblock.so |
| Catalogue (32 min) | `pypy3 sim/catalogue.py [ID ...]`; `iss` first: plain simulator, 1 min |
| Table of all 134 | `pypy3 sim/coverage.py > table.md` |
| Protocols in lock-step (40 min) | `pypy3 sim/lockhost.py [NAME ...]`, options FILTER=1, RISE=clocks |
| Several at once | `BAUD=460800 J=300 pypy3 sim/multi.py [MIX ...]` |
| cocotb as the official jobs run it | `sim/cocotb.sh rtl [TESTS]` or `sim/cocotb.sh NETLIST [TESTS]` |
| Planted bugs (45 min) | `python3 sim/mutate.py /tmp/mut 90` |
| Area, slack, hold, overflow (7 min) | `syn/chip.sh /home/claude/pnr/NAME` (net.v and placed.v land there) |
| Repository tree | `./make_repo.sh DEST` |
| Official synthesis script | `python3 syn/official_synth.py DEST OUT` (DEST not in /tmp) |
| Foundry rules on the clock gate | `apt install klayout; checks/clockgate_drc.sh` |
| Bundle | `python3 bundle.py` |

## For build 4
1. Official layout: DONE, version 1 and version 2 passed (design/versions.md).
2. A new layout idea: trial on `ptv32-lab` first, then a new version branch.
3. Next: the FPGA (design/fpga-tang-nano-20k.md). The viewer job needs GitHub Pages (Settings > Pages > Source: GitHub Actions) and the version branch allowed in the environment `github-pages`.
