# PTV-32, VERSION 2: the complete project behind the chip

**This branch is only about version 2** (layout of 29 Dec 2026, the best so far). Version 1 has its own archive, branch `ptv32-v1-complete`. Both versions have the same Verilog; version 2 changes two layout settings in `src/config.json`, so that the signals into the SRAMs are fast enough.

PTV-32 is a reprogrammable protocol chip: four equal engines (P = pin, T = time, V = value, 32-bit instructions) on Tiny Tapeout, IHP CMOS5L, 8x4 tiles, 60 MHz. This folder keeps everything that led to the frozen design of 28 Dec 2026 and to the layout of version 2.

**The rest of this branch** (`src/`, `test/`, `info.yaml`, ...) is the tree that Tiny Tapeout builds: the same files as branch `ptv32-v2`, commit `bc41f54`. Only the three workflow files differ: they ignore pushes to this archive branch, so it never starts a 3-hour build by accident.

| Folder | Content |
|---|---|
| `code/rtl` | engine Verilog, 12 files |
| `code/host/rtl` | host block, memory pairs, pads, core: 6 files |
| `code/chip/rtl` | top level `tt_um_kevalmandalia007_ptv32` |
| `code/isa/ptv.py` | assembler and simulator of one engine |
| `code/programs` | all protocol programs |
| `code/sim`, `code/host/sim`, `code/chip/sim` | tests, simulator of the whole chip, clock-by-clock comparison, planted bugs |
| `code/formal`, `code/host/formal` | formal proofs |
| `code/syn`, `code/host/syn`, `code/chip/syn` | area, timing and layout studies |
| `code/chip/repo`, `code/chip/make_repo.sh` | make the Tiny Tapeout tree from the code (with the layout settings of version 1; for version 2 use `src/config.json` of this branch) |
| `code/chip/FREEZE.txt` | checksums of the frozen files |
| `docs/isa_final` | ISA specification (`05_FINAL_ISA_SPEC.md`), all decisions (`DECISIONS.md`) and how the ISA was found |
| `docs/design` | architecture, pins, area, plans, final review with the table of all 134 protocols (`final-review.md`) |
| `docs/engine`, `docs/host`, `docs/chip` | how each block works and is tested; `docs/host/register-map.md`; the chip as one Verilog file (`docs/chip/ptv32_synth.v`) |
| `docs/hardening` | layout history: every run, the routing study, **`03_v2_trials.md`: how version 2 was found**, excerpts of its official run |
| `docs/protocols`, `docs/research`, `docs/specs` | protocol notes, catalogue and analysis, requirements |
| `docs/prototypes` | first experiments |
| `results/official_layout` | outputs and logs of the official Tiny Tapeout run 52397687348 (version 2) |
| `results/gowin` | simulation of the netlist that Gowin EDA made, Yosys trials |
| `results/v2_trials` | complete logs of the 58 trial jobs behind version 2, `summary.txt`, and the scripts that ran them |

The `*_bundle.txt` files in `docs/` hold the same code as `code/` (or older versions of it) in one text file each: `python3 docs/isa_final/unpack.py OUTDIR FILE...`

## Status on 29 Dec 2026
| Check | Result |
|---|---|
| Official layout, precheck, tests on the final netlist | pass; 16 of 16 tests |
| Slowest corner | 64.3 MHz (60 needed), setup +1.12 ns |
| Hold, worst corner | +0.056 ns, after 0.25 ns of clock uncertainty that the flow subtracts |
| Routing, LVS, antenna errors | 0 |
| Cells before fill | 31,689 |
| 134 catalogue protocols in simulation | all have a program; conditions and gaps: `docs/design/final-review.md` |
| Real hardware | not tested yet |

Slow edges: 0 (version 1: 51). Warning that remains: 1 overloaded net. Some documents quote 29.3K cells: that was an estimate before the official run.

## Run it
The scripts expect the code in `/home/claude/ptv` and the tools in `/home/claude` (Ubuntu 24.04):
```
mkdir -p /home/claude && cp -r full_project/code /home/claude/ptv && cd /home/claude/ptv
bash setup_tools.sh all; bash chip/setup.sh
sim/build.sh; chip/sim/build.sh; . /home/claude/ve/bin/activate
cd chip && pypy3 sim/catalogue.py 2 47       # SPI and SD card; without numbers: all 88 tests, 32 min
```
All commands: `docs/chip/README.md`, section "Rebuild".

To build the layout again: make a new branch from this one (`git switch -c my-build`) and push it.

`MANIFEST.sha256` lists the checksum of every file: `cd full_project && sha256sum -c MANIFEST.sha256`

Not in this branch, because it belongs to version 1: its layout outputs and reports, and the placement estimates made before it. Shared documents such as the run log mention both versions.

Third-party parts: the SRAM simulation models and the LEF in `test/sram_model` and `src/lef` come from the IHP Open PDK (Apache-2.0); the SRAM power scripts from TinyTapeout/ttihp-cmos5l-sram-example (Apache-2.0).
