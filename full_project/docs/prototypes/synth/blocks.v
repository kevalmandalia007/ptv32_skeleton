module b_flop(input clk, rst_n, d, output reg q);
  always @(posedge clk) if(!rst_n) q<=0; else q<=d;
endmodule

// Program memory in flip-flops: DEPTH x W, 1 write port, R read ports
module b_regfile #(parameter DEPTH=32, W=16, R=1, AW=$clog2(DEPTH)) (
  input clk, we, input [AW-1:0] wa, input [W-1:0] wd,
  input [R*AW-1:0] ra, output [R*W-1:0] rd);
  reg [W-1:0] m [0:DEPTH-1];
  always @(posedge clk) if (we) m[wa] <= wd;
  genvar i; generate for (i=0;i<R;i=i+1) begin: rp
    assign rd[i*W +: W] = m[ra[i*AW +: AW]]; end endgenerate
endmodule
module b_mem32x16_r1(input clk, we, input [4:0] wa, input [15:0] wd, input [4:0] ra, output [15:0] rd);
  b_regfile #(32,16,1) u(clk,we,wa,wd,ra,rd); endmodule
module b_mem32x16_r4(input clk, we, input [4:0] wa, input [15:0] wd, input [19:0] ra, output [63:0] rd);
  b_regfile #(32,16,4) u(clk,we,wa,wd,ra,rd); endmodule
module b_mem64x16_r1(input clk, we, input [5:0] wa, input [15:0] wd, input [5:0] ra, output [15:0] rd);
  b_regfile #(64,16,1) u(clk,we,wa,wd,ra,rd); endmodule

// 32-bit shift register: shift by 1 only
module b_shift1(input clk, rst_n, ld, sh, input [31:0] d, output reg [31:0] q);
  always @(posedge clk) if(!rst_n) q<=0; else if(ld) q<=d; else if(sh) q<={1'b0,q[31:1]};
endmodule
// 32-bit shift register: shift by any n (barrel shifter)
module b_shiftN(input clk, rst_n, ld, sh, input [4:0] n, input [31:0] d, output reg [31:0] q);
  always @(posedge clk) if(!rst_n) q<=0; else if(ld) q<=d; else if(sh) q<=q>>n;
endmodule

// 4-deep x 32-bit FIFO
module b_fifo4x32(input clk, rst_n, push, pop, input [31:0] din, output [31:0] dout, output full, empty);
  reg [31:0] m[0:3]; reg [2:0] wp, rp;
  assign dout=m[rp[1:0]]; assign empty=(wp==rp); assign full=(wp[1:0]==rp[1:0])&&(wp[2]!=rp[2]);
  always @(posedge clk) if(!rst_n) begin wp<=0; rp<=0; end else begin
    if(push&&!full) begin m[wp[1:0]]<=din; wp<=wp+1; end
    if(pop&&!empty) rp<=rp+1; end
endmodule

// 16-bit clock divider
module b_clkdiv(input clk, rst_n, input [15:0] div, output tick);
  reg [15:0] c; assign tick=(c==0);
  always @(posedge clk) if(!rst_n) c<=0; else c<= tick ? div-1 : c-1;
endmodule

// Programmable CRC/LFSR up to 32 bits: poly + init registers + state
module b_crc32(input clk, rst_n, cfg_we, init, bit_en, in_bit, input [31:0] cfg_poly, output reg [31:0] r);
  reg [31:0] poly; wire fb = in_bit ^ r[31];
  always @(posedge clk) if(!rst_n) begin r<=0; poly<=0; end else begin
    if(cfg_we) poly<=cfg_poly;
    if(init) r<=32'hFFFFFFFF; else if(bit_en) r <= {r[30:0],1'b0} ^ (fb ? poly : 32'd0); end
endmodule

// Pin crossbar: each of 24 pins picks 1 of 32 engine signals (5-bit select register per pin)
module b_xbar(input clk, rst_n, cfg_we, input [4:0] cfg_pin, input [4:0] cfg_sel, input [31:0] src, output [23:0] pins);
  reg [4:0] sel[0:23]; integer k;
  always @(posedge clk) if(!rst_n) begin for(k=0;k<24;k=k+1) sel[k]<=0; end
    else if(cfg_we) sel[cfg_pin]<=cfg_sel;
  genvar i; generate for(i=0;i<24;i=i+1) begin: p assign pins[i]=src[sel[i]]; end endgenerate
endmodule
