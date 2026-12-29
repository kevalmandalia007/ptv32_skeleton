# PTV-32 host block: FROZEN 27 Dec 2026 (build 2, D73), one fix 28 Dec (D75)

**A simulated RP2350 that touches only CS, SCK, MOSI and MISO boots the chip, loads a UART program, runs it, exchanges data, takes interrupts and reads the status**, at 15, 13.7, 10 and 7.5 MHz SCK and with a host that pauses. The complete RTL chip (four real engines) also runs 50 of 57 protocol tests that way.
**Freeze rule:** a change to host/rtl or to the map needs a DECISIONS.md entry and a clean `sim/all.sh`, `sim/review.py timing`, `formal/run.py`, `sim/mutate.py`, `sim/gate.sh`. Only the real layout (timing, hold) may reopen it. sha256 (first 16) of the frozen files: ptv_bus 3a8bb07cbd1cbc1c, ptv_core 28384ae333868889, ptv_hlink ca6424eb7b60b102, ptv_host 1c8efbb72e50f0f3, ptv_mempair 9eaad86702b96b59, ptv_pads 1227686b31a1bc1c.
Register map: host/register-map.md. Decisions: D67-D73. Code: host/host_bundle.txt. On GitHub (branches: design/versions.md). Nothing has run on hardware yet.
**Fix of 28 Dec (D75, Keval's yes):** an illegal word that halts its engine no longer sets the memory clash bit. Two gates in ptv_mempair, one connection in ptv_core; all tests of the freeze rule repeated, 0 differences. The program faults listed below are repaired too: 53 of 57 pass, the other three (sd, quadrature, dvp) expect a host without delay and are replaced by catalogue tests (design/final-review.md).

## Blocks (host/rtl)
| File | Job | Area, cells, flops (IHP, slow corner, clock gates) |
|---|---|---|
| ptv_hlink + ptv_host | serial link, registers, flags, interrupt line | 10,586 um2, 528, 133 (budget 18k) |
| ptv_bus | the one 32-bit bus: engine link + host words | 4,659 um2, 192, 38 |
| ptv_mempair (x2) | program memory ports, borrowing, clash report | 4,282 um2, 239, 4 each |
| ptv_pads | synchronisers, spike filter, owner, open drain | 6,227 um2, 273, 72 |
| ptv_core | wiring of the whole chip, reset synchroniser, time base | **whole chip logic 361,767 um2, 24,089 cells, 3,105 flops** |

Ideas worth knowing: one shift register sends and receives at the same time, because the incoming bit waits one place in front of it; the header clocks carry the chip state back; host words reuse the register of the engine link, so there is no second bus.

## Fits the limits
| Limit | Value |
|---|---|
| ~32K cells for 8x4 tiles | 24.1K after synthesis; **31,782 (v1) and 31,689 (v2) in the official layouts** with buffers, clock tree and hold cells (estimate was 29.3K, D79) |
| Team gate 75 % of ~652k um2 | 56 % |
| 60 MHz, slow corner 1.08 V 125 C | **+3.7 ns slack with global routes** in the proven floorplan (own target +3.5; real layout loses 1.3-3.3 ns more). The slowest path is inside an engine |
| Routing | planned overflow 0; Metal3 38 % (router of the workspace, not the official one) |
| Pins, clock, reset | 4 host pins as agreed, one clock, every flop reset (memories are not), release of rst_n synchronised |
| Hold | +0.060 ns (v1) and +0.056 ns (v2) in the official layouts, worst corner, after 0.25 ns of clock uncertainty (-0.46 ns before the repair that the flow does) |

## Tests
| Check | Result |
|---|---|
| Lock-step with a model written from the map (sim/lockstep.py), half of the traffic breaks the rules | 18 M random clocks on the final RTL, 0 differences |
| Planted bugs (sim/mutate.py) | 36 of 36 found (2 only after the stimulus was improved) |
| Proofs (formal/run.py), each fails on a planted bug | 5 of 5: serial link for any waveform and data; no word lost, doubled or misdirected on the bus; memory pair does what every owner meant unless a clash is reported; a stopped engine writes nothing; filter and pad selection |
| Netlist against RTL (sim/gate.sh) | 40,000 clocks, 0 differences, no unknown value |
| Host functions over the wires (sim/features.py) | 13 of 13: memory and register dump, pause / step, start on one clock, interrupts, 104-word program over two memories, clash report, reload while others run, flags, time base, dropped word, pad release, spike filter |
| Final review (sim/review.py timing) | timing table of the map measured on the RTL: MISO right from 64 to 112 ns, READY and interrupt line from 50 ns; 11 corner cases as written |
| Protocols on the whole RTL chip through the wires (sim/protocols.py) | 50 of 57 pass; 1 cannot run (`codecs` uses a host pin) |

## Protocol tests that did not pass behind a real host on 27 Dec (none is a fault of the host block; sd4, emmc8 and i3c repaired 28 Dec)
| Test | Why | What to do (build 5) |
|---|---|---|
| sd4, emmc8 | the program returns a wrong nibble after a pause: more than one group is under way at 15 MHz | slower clock, so that sampling falls into the same period |
| dvp | needs a word every 40 clocks, the link gives one per 133 | buffer in a borrowed memory |
| i3c | target sometimes misses its address when the controller pauses; the simulator shows it too | analyse the program |
| sd | the test puts a host behind the SD *card* role; it must answer within a few bytes | prepare the answer on the chip |
| quadrature | the test expects an answer 60 clocks after the host word | test, not chip |

Fixed on the way (D72): `can_rx` and `eth10_rx` lost the last word of a frame with any realistic host.

## Final review, 27 Dec
No fault in the RTL, so it is unchanged since the tests above. Found and fixed around it:
- the proof of the memory pair assumed too much about a stopping engine (its address is 0 only from the second stopped clock): corrected, and now proven on the engine itself;
- behaviour the map did not mention: words for an engine that is off vanish, STATUS and INFO clear at the first edge of the word, PAUSE before RUN, no "nobody" owner, 0x0D needs a first word, switching from borrower to lender in one write reports a clash;
- two ways to save up to 7 cells (0.03 % of the chip) were measured and refused: one adds four clock gates, both would replace tested RTL.

## Limits, honestly
- Pad delays (5 ns in, 8 ns out) are estimates. With other delays the sample point of MISO moves; the host can calibrate it with the chip ID.
- SCK jitter was not tested. The two processes "host" and "chip" run at a fixed frequency ratio with random phase.
- The filter adds 4 clocks to its pads; the simulator of the engine does not know it.
- Layout numbers above are workspace estimates unless marked official; the official run: hardening/01_run_log.md.

## Rebuild (rehearsed from an empty folder)
1. `project_read` engine/engine_v13_bundle.txt, host/host_bundle.txt and isa_final/unpack.py (the bundles arrive as files).
2. `python3 unpack.py /home/claude/ptv ENGINE_FILE HOST_FILE; cd /home/claude/ptv; bash setup_tools.sh all; chmod +x sim/*.sh host/sim/*.sh host/syn/*.sh syn/*.sh`
3. `host/sim/all.sh 60` (12 min).

| What | Command (in /home/claude/ptv/host) |
|---|---|
| One protocol over the wires | `pypy3 sim/protocols.py i2c` (T=clocks per SCK, J=longest pause) |
| Proofs | `python3 formal/run.py [--selftest]` |
| Planted bugs | `python3 sim/mutate.py /tmp/mut 25` |
| Netlist against RTL | `sim/gate.sh 40000` |
| Area of the host block | `cd syn; DEF=-DPTV_ICG ../../syn/area.sh ptv_host ../rtl/ptv_host.v ../rtl/ptv_hlink.v ../../rtl/ptv_reg.v` |
| Whole chip: area, slack, overflow (9 min) | `syn/chip.sh /home/claude/pnr/NAME` |
| Host library, the model for the RP2350 code | sim/rp2350.py (Link = bits, Api = register map) |
