module chk(input clk, rst_n, run, cfg_we, tx_we, rx_re, input [3:0] cfg_a, input [31:0] ins, cfg_d, input [23:0] pads, output bad);
  ptv_engine_skel u(.clk(clk),.rst_n(rst_n),.run(run),.ins(ins),.cfg_we(cfg_we),.cfg_a(cfg_a),.cfg_d(cfg_d),.pads(pads),.tx_we(tx_we),.tx_d(cfg_d),.rx_re(rx_re),.rx_served(4'd0),.ld_data(ins),.tb(48'd0),.flags(8'd0),.crc_val(32'd0));
  assign bad = u.tz != (u.timer == 0);
endmodule
