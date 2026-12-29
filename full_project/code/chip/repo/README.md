# PTV-32: a reprogrammable protocol emulator

Entry for the Jane Street Protocol Emulator ASIC competition. Tiny Tapeout, IHP SG13CMOS5L 130 nm, 8x4 tiles, 60 MHz.
Four programmable engines; every protocol is a program. Data sheet: [docs/info.md](docs/info.md).

| Folder | Content |
|---|---|
| `src/` | RTL (top: `project.v`), LibreLane configuration with the floorplan of the eight SRAM macros |
| `test/` | cocotb tests for RTL and gate-level netlist: `cd test; make` |
| `verif/isa/ptv.py` | assembler and clock-exact simulator of an engine |
| `verif/chip/sim/chipsim.py` | clock-exact simulator of the whole chip, pads in, pads out |
| `verif/programs/` | protocol programs |
| `verif/host/sim/rp2350.py` | host library, as a model |

SRAM power plug-in (`librelane_plugin_sram_pdn.py`, `odb_stripes.py`, `src/pdn_cfg.tcl`) from TinyTapeout/ttihp-cmos5l-sram-example, SRAM
simulation model from the IHP Open PDK, both Apache-2.0. Router reserve 5 % (`GRT_ADJUSTMENT`): the same finding was published before us by
josusanmartin/wirelingo, as5161/tt-polyglot and Parthiv191/JS-ASIC. License: Apache-2.0.
