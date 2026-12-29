/*
 * PTV-32: a reprogrammable protocol emulator. Top level for Tiny Tapeout (IHP SG13CMOS5L, 8x4 tiles, 60 MHz).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Four PTV-32 engines (ptv_engine), one 32-bit bus between them and the host (ptv_bus), a 4-wire host link (ptv_host),
 * pad logic (ptv_pads) and, here, the program memories: 64 x 32 bits per engine, each made of two IHP SRAM macros.
 * Host: ui_in[7] CS, ui_in[6] SCK, ui_in[5] MOSI, uo_out[7] MISO / interrupt. The other 20 pads belong to the protocols.
 */
`default_nettype none
module tt_um_kevalmandalia007_ptv32 (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,       // 1 = drive
    input  wire       ena,          // always 1 while the design has power
    input  wire       clk,
    input  wire       rst_n
);
    wire [23:0]  a;                 // word address, 6 bits per engine
    wire [7:0]   w;                 // write enable, {high half, low half} per engine
    wire [127:0] d, q;
    ptv_core core (.clk(clk), .rst_n(rst_n), .ui_in(ui_in), .uio_in(uio_in), .uo_out(uo_out), .uio_out(uio_out), .uio_oe(uio_oe),
        .s_addr(a), .s_we(w), .s_wdata(d), .s_rdata(q));

    // The instance names are used by the floorplan in config.json. A_DLY must be tied high (macro data sheet).
    RM_IHPSG13_1P_64x16_c2 sram_e0_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[0]), .A_REN(!w[0]), .A_ADDR(a[5:0]),   .A_DIN(d[15:0]),    .A_DLY(1'b1), .A_DOUT(q[15:0]));
    RM_IHPSG13_1P_64x16_c2 sram_e0_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[1]), .A_REN(!w[1]), .A_ADDR(a[5:0]),   .A_DIN(d[31:16]),   .A_DLY(1'b1), .A_DOUT(q[31:16]));
    RM_IHPSG13_1P_64x16_c2 sram_e1_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[2]), .A_REN(!w[2]), .A_ADDR(a[11:6]),  .A_DIN(d[47:32]),   .A_DLY(1'b1), .A_DOUT(q[47:32]));
    RM_IHPSG13_1P_64x16_c2 sram_e1_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[3]), .A_REN(!w[3]), .A_ADDR(a[11:6]),  .A_DIN(d[63:48]),   .A_DLY(1'b1), .A_DOUT(q[63:48]));
    RM_IHPSG13_1P_64x16_c2 sram_e2_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[4]), .A_REN(!w[4]), .A_ADDR(a[17:12]), .A_DIN(d[79:64]),   .A_DLY(1'b1), .A_DOUT(q[79:64]));
    RM_IHPSG13_1P_64x16_c2 sram_e2_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[5]), .A_REN(!w[5]), .A_ADDR(a[17:12]), .A_DIN(d[95:80]),   .A_DLY(1'b1), .A_DOUT(q[95:80]));
    RM_IHPSG13_1P_64x16_c2 sram_e3_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[6]), .A_REN(!w[6]), .A_ADDR(a[23:18]), .A_DIN(d[111:96]),  .A_DLY(1'b1), .A_DOUT(q[111:96]));
    RM_IHPSG13_1P_64x16_c2 sram_e3_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[7]), .A_REN(!w[7]), .A_ADDR(a[23:18]), .A_DIN(d[127:112]), .A_DLY(1'b1), .A_DOUT(q[127:112]));

    wire _unused = &{ena, 1'b0};
endmodule
`default_nettype wire
