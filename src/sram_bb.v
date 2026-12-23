/*
 * Black-box declaration of the IHP SRAM macro RM_IHPSG13_1P_64x16_c2 (no bit mask, no BIST),
 * for synthesis and linting. Layout and timing come from the PDK (MACROS in src/config.json).
 * Port list from IHP-Open-PDK ihp-sg13g2/libs.ref/sg13g2_sram/verilog/RM_IHPSG13_1P_64x16_c2.v.
 */
`default_nettype none
`ifndef SIM
/* verilator lint_off UNDRIVEN */
/* verilator lint_off UNUSEDSIGNAL */
(* blackbox *)
module RM_IHPSG13_1P_64x16_c2 (
    input  wire        A_CLK,
    input  wire        A_MEN,
    input  wire        A_WEN,
    input  wire        A_REN,
    input  wire [5:0]  A_ADDR,
    input  wire [15:0] A_DIN,
    input  wire        A_DLY,
    output wire [15:0] A_DOUT
);
endmodule
/* verilator lint_on UNUSEDSIGNAL */
/* verilator lint_on UNDRIVEN */
`endif
