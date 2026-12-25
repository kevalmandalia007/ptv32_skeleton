// PTV-32 v1.1 datapath (dp_v2 of isa_final/checks/synth with the v1.1 CFG read set: D42 as reduced by D45).
module ptv_dp(
  input [3:0] op, input [4:0] n, input [2:0] src, input [2:0] aop, input [1:0] asel, input bi, input [9:0] bimm, input [1:0] bsel,
  input [1:0] mov_op, input [14:0] simm, input [2:0] cfg_sel,
  input [31:0] x, y, z, w, osr, isr, input [15:0] pins, input [31:0] ld_data, fifo_word, input rev_pull, rev_push,
  input [31:0] timer, tb_lo, input [15:0] tb_hi, input [31:0] crc, input [9:0] status,
  output reg [31:0] wbus, output [31:0] osr_next, isr_next, out_data, osr_load, push_word);
  wire [5:0] nn = (n == 0) ? 6'd32 : {1'b0, n};
  wire [31:0] mask = ~(nn[5] ? 32'd0 : 32'hFFFFFFFF << nn[4:0]);   // nn low bits set; no subtractor (a ripple in area mode)
  wire [31:0] r_of [0:3]; assign r_of[0] = x; assign r_of[1] = y; assign r_of[2] = z; assign r_of[3] = w;
  wire is_alu = op == 7, is_dec = op == 0;
  wire [31:0] A = r_of[asel], B = bi ? {22'd0, bimm} : r_of[bsel];
  reg [31:0] s; always @* case (src) 0: s = {16'd0, pins}; 1: s = x; 2: s = y; 3: s = z; 4: s = w; 5: s = 0; 6: s = isr; default: s = osr; endcase
  wire [5:0] kr = is_alu ? {1'b0, B[4:0]} : nn;
  wire [31:0] rin = is_alu ? A : osr, lin = is_alu ? A : isr;
  wire [31:0] rsh = kr[5] ? 32'd0 : rin >> kr[4:0];
  wire [31:0] lsh = kr[5] ? 32'd0 : lin << kr[4:0];
  assign out_data = osr & mask;
  assign osr_next = rsh;
  assign isr_next = lsh | (s & mask);
  wire [31:0] fw_r, isr_r, s_r;
  genvar i; generate for (i = 0; i < 32; i = i + 1) begin : g
    assign fw_r[i] = fifo_word[31 - i]; assign isr_r[i] = isr[31 - i]; assign s_r[i] = s[31 - i]; end endgenerate
  assign osr_load = rev_pull ? fw_r : fifo_word;
  assign push_word = rev_push ? isr_r : isr;
  wire sub = ~is_dec & (aop == 1);
  wire [31:0] ad_b = is_dec ? 32'hFFFFFFFF : (sub ? ~B : B);
  wire [31:0] sum; add32 u_add(.a(A), .b(ad_b), .ci(sub), .s(sum));
  reg [31:0] alu_r;
  always @* case (aop) 0, 1: alu_r = sum; 2: alu_r = A & B; 3: alu_r = A | B; 4: alu_r = A ^ B; 5: alu_r = lsh; default: alu_r = rsh; endcase
  wire [31:0] movv = mov_op == 1 ? ~s : mov_op == 2 ? s_r : s;
  reg [31:0] cfgv;
  always @* case (cfg_sel) 0: cfgv = timer; 1: cfgv = tb_lo; 2: cfgv = {16'd0, tb_hi}; 3: cfgv = crc; default: cfgv = {22'd0, status}; endcase
  always @* case (op) 0: wbus = sum; 3: wbus = out_data; 5: wbus = movv; 6: wbus = {17'd0, simm}; 7: wbus = alu_r; 9: wbus = ld_data; default: wbus = cfgv; endcase
endmodule
// 32-bit adder with carry in, Sklansky parallel-prefix carries: 5 levels instead of a 32-bit ripple. Used only in the ALU,
// where the operands arrive late (after the SRAM access). With area-driven synthesis "a + b" becomes a ripple (6.5 ns, slow corner).
module add32(input [31:0] a, b, input ci, output [31:0] s);
  wire [31:0] g [0:5]; wire [31:0] p [0:5];
  assign g[0] = {a[31:1] & b[31:1], (a[0] & b[0]) | (ci & (a[0] ^ b[0]))}; assign p[0] = a ^ b;
  genvar l, i;
  generate for (l = 0; l < 5; l = l + 1) begin : lv
    for (i = 0; i < 32; i = i + 1) begin : bt
      if ((i >> l) & 1) begin : m
        localparam integer j = ((i >> l) << l) - 1;       // last bit of the block below
        assign g[l+1][i] = g[l][i] | (p[l][i] & g[l][j]); assign p[l+1][i] = p[l][i] & p[l][j];
      end else begin : t assign g[l+1][i] = g[l][i]; assign p[l+1][i] = p[l][i]; end
    end end endgenerate
  assign s = p[0] ^ {g[5][30:0], ci};
endmodule
