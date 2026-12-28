`default_nettype none
module engine_macro (
    input wire clk, rst_n, run, tx_we, rx_host_pop, nb_we, host_we, cfg_we, input wire [3:0] cfg_a, input wire [31:0] cfg_d, crc_val, input wire [23:0] pads, input wire [31:0] tx_data, nb_rdata, nb_wdata, input wire [5:0] nb_addr,
    input wire [3:0] rx_served, input wire [7:0] flags, input wire [47:0] timebase, output wire [23:0] pin_val, pin_dir,
    output wire [2:0] tx_level, rx_level, output wire [31:0] rx_data, wdata, output wire [4:0] rx_tag, output wire [7:0] flag_set, flag_clr, output wire irq, crcb, crce, output wire [6:0] addr, output wire st
);
    wire [31:0] q; reg far; wire [6:0] fa, la; wire ld; assign addr = ld ? la : fa;
    always @(posedge clk) far <= addr[6];
    wire [31:0] ins = far ? nb_rdata : q;
    wire [5:0]  a = run ? addr[5:0] : nb_addr;
    wire [31:0] d = run ? wdata : nb_wdata;
    wire w = run ? ld & st & !addr[6] : nb_we | host_we;
    RM_IHPSG13_1P_64x16_c2 sram_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w), .A_REN(!w), .A_ADDR(a), .A_DIN(d[15:0]),  .A_DLY(1'b1), .A_DOUT(q[15:0]));
    RM_IHPSG13_1P_64x16_c2 sram_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w), .A_REN(!w), .A_ADDR(a), .A_DIN(d[31:16]), .A_DLY(1'b1), .A_DOUT(q[31:16]));
    ptv_engine_skel u (.clk(clk), .rst_n(rst_n), .run(run), .ins(ins), .fetch_addr(fa), .ldst(ld), .st(st), .ldst_addr(la), .st_data(wdata), .ld_data(ins), .pads(pads), .pin_val(pin_val), .pin_dir(pin_dir),
        .cfg_we(cfg_we), .cfg_a(cfg_a), .cfg_d(cfg_d), .tx_we(tx_we), .tx_d(tx_data), .rx_re(rx_host_pop), .rx_q(rx_data), .tx_lvl(tx_level), .rx_lvl(rx_level), .rx_tag(rx_tag), .rx_served(rx_served),
        .tb(timebase), .flags(flags), .flag_set(flag_set), .flag_clr(flag_clr), .irq(irq), .crc_val(crc_val), .crc_bit(crcb), .crc_en(crce));
endmodule
