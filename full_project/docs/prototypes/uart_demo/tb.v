`timescale 1ns/1ps
module tb;
  reg clk = 0, rst_n = 0;  always #8.333 clk = ~clk;   // ~60 MHz
  reg [15:0] tx_mem [0:31], rx_mem [0:31];
  wire [4:0] tx_pc, rx_pc;  wire [7:0] tx_pins, rx_pins;
  reg  [7:0] msg [0:2];  integer sent = 0, got = 0, errors = 0;
  wire tx_pop, rx_push, unused_pop, unused_push;  wire [31:0] rx_word, unused_word;

  engine TX (.clk(clk), .rst_n(rst_n), .tick(1'b1), .pc_o(tx_pc), .instr(tx_mem[tx_pc]),
    .side_cfg(2'd2), .out_base(3'd0), .side_base(3'd0), .in_base(3'd0),
    .wrap_top(5'd3), .wrap_bottom(5'd0), .pins_in(8'hFF), .pins_out(tx_pins),
    .txf_valid(sent < 3), .txf_data({24'd0, msg[sent]}), .txf_pop(tx_pop),
    .rxf_push(unused_push), .rxf_data(unused_word));

  engine RX (.clk(clk), .rst_n(rst_n), .tick(1'b1), .pc_o(rx_pc), .instr(rx_mem[rx_pc]),
    .side_cfg(2'd0), .out_base(3'd0), .side_base(3'd0), .in_base(3'd0),
    .wrap_top(5'd5), .wrap_bottom(5'd0), .pins_in({7'h7F, tx_pins[0]}),  // loopback
    .pins_out(rx_pins), .txf_valid(1'b0), .txf_data(32'd0), .txf_pop(unused_pop),
    .rxf_push(rx_push), .rxf_data(rx_word));

  always @(posedge clk) if (tx_pop) sent <= sent + 1;
  always @(posedge clk) if (rx_push) begin
    $display("RX byte %0d: %02h (expected %02h)", got, rx_word[31:24], msg[got]);
    if (rx_word[31:24] !== msg[got]) errors = errors + 1;
    got <= got + 1;
  end
  initial begin
    $readmemh("tx.hex", tx_mem);  $readmemh("rx.hex", rx_mem);
    msg[0] = 8'h55; msg[1] = 8'h4B; msg[2] = 8'hA3;
    #50 rst_n = 1;
    #(8.333*2*8*10*3 + 2000);
    if (got == 3 && errors == 0) $display("RTL PASS"); else $display("RTL FAIL");
    $finish;
  end
endmodule
