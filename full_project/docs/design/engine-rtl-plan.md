# Engine RTL: build order and kick-off notes (agreed with Keval, 25 Dec 2026)

**New chat: read claude/HANDOFF.md "CURRENT STATE", then this file, then engine/README.md. Step 1 is DONE and the engine is FROZEN (26 Dec 2026, D66); step 2, the host register map, is next.** Functionality checklist: engine/audit.md.
What step 1 changes for the later steps:
- ISA is v1.3 (D54-D61). Simulator, RTL, programs and tests are all in engine/engine_v13_bundle.txt; the older bundles are only needed for the 24 original test files.
- Step 2: the engine has no configuration bus. The host block needs, per engine: SRAM write, run, pause, step, reset, TX/RX FIFO access, status, pc; and shared: flags, pad ownership, IRQ. Set-up goes through a boot program (rules in engine/README.md).
- Step 3: no shared CRC units (one per engine, D55); flags are registered (D56); no second output flop (D65). sim/quad_tb.v already connects four engines, the link, flags and pads and equals the simulator: start from it.
- Step 4: clock gating (`PTV_ICG`) saves ~10 % area but is new to the layout flow: check hold after the clock tree. Build with `PTV_ICG` and `PTV_CELLS`. The +3.5 ns slack target below is just missed (+3.3 ns placed, +3.0 ns with global routes; the stand-in has +2.8 / +2.3). `SYNTH_STRATEGY DELAY 0` was tried and is not better.
- Still open from the hard requirement: ~80 catalogue protocols have no program of their own (proof 2 below); every one of the 19 families has at least one.

## Order (agreed)
| Step | Build | Done when |
|---|---|---|
| 1 | **One real engine** | matches the simulator (isa/ptv.py) on every clock: first UART, SPI, I2C, then all 40 programs, then random legal programs; the risk-list protocols pass in the simulator before the RTL is frozen |
| 2 | **Host register map** (short spec), then the host block | loads a program, starts it, moves data, also over a slow link |
| 3 | **Full chip**: 4 engines, engine link, pin subsystem, flags, time base, memory borrowing | several protocols at once, still equal to the simulator |
| 4 | **Tang Nano 20K + real layout** | runs on hardware; official gds + precheck pass again |

Why the engine first: it depends only on the frozen ISA. Only the host block needs the register map, so give the engine its configuration as plain input wires for now.
Plan dates: RTL by 31 Dec (tight), real GDS by 8 Jan, submit by 17 Jan. If it slips: cut extra protocols, not testing.
Working style: Claude recommended block by block with a short explanation of each (Keval wants to learn the thinking); Keval has not chosen explicitly.

## HARD REQUIREMENT (Keval, 26 Dec 2026): all 134 catalogue protocols, and new ones
"The engine should run all the 134 programs and also new protocols." Nothing in the engine may be specific to one protocol.

**Where we stand (honest):**
- On paper: all 134 use only 80 building blocks and all 80 map to the ISA (isa_final/01). Pins fit for all 134 (protocols/ref/pin-fit.md; 3 of them only with option A).
- In the simulator: 40 programs exist. They cover the 16 tier-1 protocols in both roles, 10BASE-T and USB low-speed TX, plus 8 blind protocols outside the design set (MDB, HDQ, RC-MM, UNI/O, SLIP, TPI, 4B/5B; USB-LS TX counted there too). **The other ~115 catalogue protocols have no program yet.**
- D45 removed the line coder, matchers and captures because no tier-1 program used them. The tight protocols below were never run without them.

**How it is met: two separate proofs**
1. Engine = simulator for EVERY legal instruction sequence, not only the 40 programs: random legal programs, random configuration, stalls, random pin input, all special registers, all illegal words. Then whatever runs in the simulator runs on the chip.
2. A simulator program with an independent model for each of the 134. Many differ only in constants, so go family by family (19 families, research/decomposition/00-synthesis.md).

**Do the tightest ones in the simulator BEFORE the engine RTL is frozen** (a missing feature is cheap now, expensive later). Suggested risk list, chosen from decomposition-matrix.csv by ticks per operation and by dependence on removed helpers: S/PDIF and AES3 RX (128, 129), CAN FD (107), RMII / MII (41, 40), SD 4-bit and eMMC (48, 49), I2C Hs-mode (36), quadrature (97), TDM (126), BiSS-C / EnDat (111, 113), E1 (24), DVP camera (134), HUB75 (91), VGA (133), logic analyser and pattern generator (58, 59), USB-LS receive (6, 7).
If one fails: shrink the claim or change the ISA through DECISIONS.md with a full regression. Never patch the RTL alone.

**What "runs" means:** at the rate in the catalogue (often below the official maximum), with external transceivers where the standard needs them, and with the host doing the upper layers. Four engines, 20 protocol pins and 64/128 words limit how many run at once. Out of reach: USB full speed and faster, and multi-level or analog signalling.

## Set up the workspace
1. Simulator: `project_read` the six bundles and isa_final/unpack.py, unpack in the order written in unpack.py. Checked 25 Dec: a fresh unpack passes the audit and test_link.py, and the outputs equal the master copy.
2. Repo: github.com/kevalmandalia007/ptv32_skeleton, start from main 0690178 on a NEW branch (e.g. `engine-rtl`). gds.yaml runs a 3 h build on a push to ANY branch: remove it on the new branch or put `[skip ci]` in the commit message.
3. The repo is PUBLIC, so competitors can read what is pushed. Ask Keval before pushing the real engine, simulator or programs.

## Sources of truth
- Behaviour: isa/ptv.py (v1.2), then isa_final/05_FINAL_ISA_SPEC.md. If they differ, stop and settle it in DECISIONS.md.
- Rules easy to miss: D37 (pin effects at issue), D40 (eager autopull), D41 (bit order at the FIFO boundary), D44 (first instruction on clock 4 after enable, edge history loaded, event latches cleared), D09 (WAIT wakes on any clock and re-phases the divider), D22 (LOAD/STORE 2 ticks), D15 (illegal word halts), D49/D50 (PUSH destination, FIFO 2 deep).
- Reusable RTL in the repo: `ptv_dp.v` (datapath with the fast adder and mask; proven only for adder and mask, check the rest against the simulator), `ptv_link.v` (engine link, 4.3 M random deliveries passed), `ptv_comb.v` (next-PC and conditions, used for area numbers), SRAM hookup in `project.v`. `ptv_engine_skel.v` is a stand-in: do NOT build on its control logic.

## Suggested blocks inside step 1
1. Fetch, next PC, decode, SRAM (synchronous read: the next PC must be ready before the clock edge), start rule.
2. Divider, delay, timer, WAIT with timeout and re-phase.
3. Registers, ALU, MOV/SET, shift registers with counters.
4. FIFOs, PUSH/PULL, autopush/autopull, stalls.
5. Pin windows, side-set, open drain, input sync, event latches.
6. Flags, CFG registers, CRC hook, LOAD/STORE, illegal-word halt.

## Checks after every block
- Co-simulation: compare PC, registers, OSR/ISR + counters, FIFO levels, flags and pins on every clock; random legal programs in addition to the 40 real ones.
- Timing: scripts/local/loop.sh (4 min), aim for >= +3.5 ns estimated slack in the slow corner.
- Layout: branch routing-gate when the four engines are in (planned overflow must be 0).
- Follow hardening/02_routing_study.md "Rules for the real RTL".

## Constraints to keep checking
60 MHz slow corner (1.08 V, 125 C); 8x4 tiles, single horizontal signal layer; no reset value on SRAM words; every flop reset; Tiny Tapeout flow only; precheck must pass; 20 protocol pins + 4 host pins.
