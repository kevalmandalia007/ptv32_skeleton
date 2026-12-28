# Gowin EDA (Tang Nano 20K), 28 Dec 2026
The chip synthesises: 13,192 logic cells (64 %), 3,105 flip-flops, 8 block RAMs, 0 latches, speed estimate 55.5 MHz without a timing file. Details: `docs/design/fpga-tang-nano-20k.md`.

| File | Content |
|---|---|
| gowin_net_sim.v.gz | netlist written by Gowin EDA, with small simulation models of its cells in front (a local folder name was removed) |
| lockgw.cpp, run.py, run2.py | compare that netlist with the chip simulator on every clock: 675,762 random clocks, 0 differences |
| adds.py | 1,200 additions and subtractions, all right |
| yosys_*.txt | cell counts from Yosys: generic, Gowin, Xilinx |
