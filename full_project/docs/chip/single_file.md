# The whole chip as one Verilog file (28 Dec 2026)

| File | Use |
|---|---|
| chip/ptv32_synth.v | **for synthesis tools and simulation**: 19 frozen files word for word + a plain 64 x 16 memory. Top `tt_um_kevalmandalia007_ptv32`, clock `clk` 60 MHz (`create_clock -name clk -period 16.667 [get_ports clk]`) |
| chip/ptv32_full_chip.v | reading copy with IHP's empty SRAM shell; do not synthesise it for an FPGA |
| chip/make_single_file.py | makes both from the unpacked tree (chip/README.md, Rebuild) |

These are copies: changes go into the separate files (frozen, D80), then run the script again. The Tiny Tapeout build uses the separate files.
Options in ptv32_synth.v: `PTV_SRAM_MACRO` (memories as empty boxes: logic only, or IHP's macro), `PTV_ICG` and `PTV_CELLS` (IHP library cells, need the IHP library). Default: none.

## Checked on 28 Dec
- Icarus -g2001 / -g2005 / -g2012, Verilator and slang (1364-2005 and 1800-2017): 0 errors, width and unused-signal warnings only.
- Yosys 0.72: generic gates, Xilinx 7-series and Gowin without errors, no combinational loop.
- Lock-step with the chip simulator, 0 differences: 774,752 random chip clocks; uart, spi, i2c, can pass.
- Generic gate netlist: identify and UART tests of the cocotb folder pass.
- Not run: Vivado, Quartus, Gowin EDA, any timing on an FPGA.

## Yosys results
### Generic gates (memories as flops)
```
    50151 cells
     1410   $_ANDNOT_
     8762   $_AND_
     2623   $_DFFE_PN0P_
       96   $_DFFE_PN1P_
      128   $_DFFE_PN_
     8192   $_DFFE_PP_
      282   $_DFF_PN0_
      104   $_DFF_PN1_
    10899   $_MUX_
     7540   $_NAND_
     1813   $_NOR_
      575   $_NOT_
     1957   $_ORNOT_
     3635   $_OR_
      677   $_XNOR_
      838   $_XOR_
```
### Generic gates, PTV_SRAM_MACRO
```
    28484 cells
     1083   $_ANDNOT_
     6463   $_AND_
     2623   $_DFFE_PN0P_
       96   $_DFFE_PN1P_
      282   $_DFF_PN0_
      104   $_DFF_PN1_
     5038   $_MUX_
     5536   $_NAND_
     1270   $_NOR_
      543   $_NOT_
      706   $_ORNOT_
     2613   $_OR_
      680   $_XNOR_
      827   $_XOR_
        8   RM_IHPSG13_1P_64x16_c2
```
### Xilinx 7-series
```
    13841 cells
        1   BUFG
      160   CARRY4
     2905   FDCE
      200   FDPE
      128   FDRE
       19   IBUF
      171   INV
        6   LUT1
     1909   LUT2
     2358   LUT3
     1245   LUT4
     2615   LUT5
     1288   LUT6
       46   MUXF7
       18   MUXF8
       24   OBUF
      128   RAM64X1S
```
### Gowin
```
    23556 cells
     1183   ALU
      282   DFFC
     2623   DFFCE
      128   DFFE
      104   DFFP
       96   DFFPE
        1   GND
       19   IBUF
     1904   LUT1
     1687   LUT2
     4473   LUT3
     6443   LUT4
     2926   MUX2_LUT5
      577   MUX2_LUT6
      233   MUX2_LUT7
      104   MUX2_LUT8
       24   OBUF
      128   RAM16SDP4
        1   VCC
```
Commands: `read_verilog [-DPTV_SRAM_MACRO] ptv32_synth.v; synth -top tt_um_kevalmandalia007_ptv32 -flatten`, or `synth_xilinx -top ... -flatten`, `synth_gowin -top ...`; then `check -assert; stat`.
