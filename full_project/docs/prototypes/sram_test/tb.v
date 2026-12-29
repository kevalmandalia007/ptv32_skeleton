`timescale 1ns/1ps
module tb;
  reg clk=0, men=1, wen=0, ren=0; reg [5:0] a=0; reg [15:0] d=0; wire [15:0] q;
  RM_IHPSG13_1P_64x16_c2 m(.A_CLK(clk),.A_MEN(men),.A_WEN(wen),.A_REN(ren),.A_ADDR(a),.A_DIN(d),.A_DLY(1'b1),.A_DOUT(q));
  always #8.333 clk=~clk;   // 60 MHz
  initial begin
    @(negedge clk) a=6'd5; d=16'hBEEF; wen=1;
    @(negedge clk) wen=0; a=6'd9; d=16'h1234; wen=1;
    @(negedge clk) wen=0; ren=1; a=6'd5;
    @(negedge clk) $display("read addr5 = %h", q); a=6'd9;
    @(negedge clk) $display("read addr9 = %h", q); a=6'd7;
    @(negedge clk) $display("read addr7 (never written) = %h", q);
    $finish;
  end
endmodule
