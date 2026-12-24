/* Tiny signoff test: the 8 SRAMs, floorplan and power grid of PTV-32 with almost no logic, so the whole flow takes minutes. */
`default_nettype none
module tt_um_ptv32_skeleton #(parameter FILL = 0) (
    input  wire [7:0] ui_in, output wire [7:0] uo_out,
    input  wire [7:0] uio_in, output wire [7:0] uio_out, output wire [7:0] uio_oe,
    input  wire ena, input wire clk, input wire rst_n);
  reg [23:0] s [0:7]; reg [15:0] c [0:7]; wire [15:0] d [0:7]; reg [7:0] o, u;
  genvar g; generate for (g = 0; g < 8; g = g + 1) begin : k
    always @(posedge clk) if (!rst_n) begin s[g] <= 0; c[g] <= 0; end else begin
      s[g] <= {s[g][22:0], g == 0 ? ui_in[0] ^ (^uio_in) : s[(g + 7) % 8][23]}; c[g] <= ui_in[1] ? d[g] : {c[g][14:0], ui_in[2 + g % 6]}; end
  end endgenerate
  always @(posedge clk) begin o <= {^c[7], ^c[6], ^c[5], ^c[4], ^c[3], ^c[2], ^c[1], ^c[0]}; u <= c[ui_in[4:2]][7:0]; end
  assign uo_out = o; assign uio_out = u; assign uio_oe = {8{o[0] & ena}};
`define S(n, i) RM_IHPSG13_1P_64x16_c2 n (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(s[i][22]), .A_REN(!s[i][22]), .A_ADDR(s[i][21:16]), .A_DIN(s[i][15:0]), .A_DLY(1'b1), .A_DOUT(d[i]));
  `S(sram_e0_lo, 0) `S(sram_e0_hi, 1) `S(sram_e1_lo, 2) `S(sram_e1_hi, 3) `S(sram_e2_lo, 4) `S(sram_e2_hi, 5) `S(sram_e3_lo, 6) `S(sram_e3_hi, 7)
endmodule
