// Real chip with the SRAM macros, for layout studies. Start of the top level of build 3; instance names as in the proven floorplan.
`default_nettype none
module tt_um_ptv32 (input wire [7:0] ui_in, uio_in, output wire [7:0] uo_out, uio_out, uio_oe, input wire ena, clk, rst_n);
    wire [23:0] a; wire [7:0] w; wire [127:0] d, q;
    ptv_core core (.clk(clk), .rst_n(rst_n), .ui_in(ui_in), .uio_in(uio_in), .uo_out(uo_out), .uio_out(uio_out), .uio_oe(uio_oe), .s_addr(a), .s_we(w), .s_wdata(d), .s_rdata(q));
`define MEM(k) \
    RM_IHPSG13_1P_64x16_c2 sram_e``k``_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[2*k]),   .A_REN(!w[2*k]),   .A_ADDR(a[6*k +: 6]), .A_DIN(d[32*k +: 16]),    .A_DLY(1'b1), .A_DOUT(q[32*k +: 16])); \
    RM_IHPSG13_1P_64x16_c2 sram_e``k``_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[2*k+1]), .A_REN(!w[2*k+1]), .A_ADDR(a[6*k +: 6]), .A_DIN(d[32*k+16 +: 16]), .A_DLY(1'b1), .A_DOUT(q[32*k+16 +: 16]));
    `MEM(0) `MEM(1) `MEM(2) `MEM(3)
endmodule
`default_nettype wire
