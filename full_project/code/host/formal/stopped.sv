// What mempair.sv assumes about a stopped engine, proven on the engine itself.
module p_stopped (input wire clk, input wire run, pause, step, input wire [31:0] mr, input wire [23:0] pads, input wire tx_we, hp, input wire [31:0] txd, input wire [3:0] sv, input wire [7:0] fl);
 reg rst_n = 0; always @(posedge clk) rst_n <= 1; wire [6:0] a; wire [1:0] w; wire irq, hl; wire [7:0] fs, fc;
 ptv_engine u (.clk(clk), .rst_n(rst_n), .run(run), .pause(pause), .step(step), .paused(), .mem_addr(a), .mem_we(w), .mem_wdata(), .mem_rdata(mr), .pads(pads), .pin_val(), .pin_od(), .pin_dir(), .tx_we(tx_we), .tx_data(txd), .tx_level(), .rx_data(), .rx_tag(), .rx_served(sv), .rx_host_pop(hp), .rx_level(), .flags(fl), .flag_set(fs), .flag_clr(fc), .timebase(48'd0), .irq(irq), .irq_cause(), .halted(hl), .pc());
 reg wrote = 0; always @(posedge clk) begin wrote <= rst_n & (w != 0); if (rst_n & hl) a_hlt: assert (!wrote & w == 0); end
 reg was = 0; always @(posedge clk) begin was <= !run; 
   if (!run) begin a_we: assert (w == 0); a_irq: assert (!irq & fs == 0 & fc == 0); if (was) a_adr: assert (a == 0); end end
endmodule
