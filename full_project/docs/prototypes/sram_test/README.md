# IHP SRAM macro smoke test (17 Dec 2026)
Write/read test of RM_IHPSG13_1P_64x16_c2 at 60 MHz with the IHP-Open-PDK Verilog model.
Model files: IHP-Open-PDK/ihp-sg13g2/libs.ref/sg13g2_sram/verilog/RM_IHPSG13_1P_64x16_c2.v and RM_IHPSG13_1P_core_behavioral.v (sg13cmos5l_sram is a symlink to sg13g2_sram).
Run:
  iverilog -g2012 -DFUNCTIONAL -o sim tb.v $V/RM_IHPSG13_1P_64x16_c2.v $V/RM_IHPSG13_1P_core_behavioral.v && vvp sim
Result: addr5 = beef, addr9 = 1234, never-written addr7 = xxxx (SRAM not reset, as expected).
Notes: without -DFUNCTIONAL Icarus reads X (it does not drive the $setuphold delayed signals). A_DLY tied to 1 here: confirm against the TT CMOS5L SRAM example repo. No bit mask on this macro: stores are 16-bit per macro.
