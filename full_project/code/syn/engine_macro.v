// Timing wrapper: one engine with its SRAM pair and the chip-level multiplexers in front of and behind the macros.
`default_nettype none
module engine_macro (
    input wire clk, rst_n, run, pause, step, tx_we, rx_host_pop, nb_we, host_we, input wire [23:0] pads, input wire [31:0] tx_data, nb_rdata, nb_wdata, input wire [5:0] nb_addr,
    input wire [3:0] rx_served, input wire [7:0] flags, input wire [47:0] timebase, output wire [15:0] pin_val, pin_od, output wire [7:0] pin_dir,
    output wire [1:0] tx_level, rx_level, output wire [31:0] rx_data, wdata, output wire [4:0] rx_tag, output wire [7:0] flag_set, flag_clr, output wire irq, output wire [2:0] irq_cause,
    output wire halted, paused, output wire [6:0] pc, addr, output wire [1:0] we
);
    wire [31:0] q; reg far;
    always @(posedge clk) far <= addr[6];
    // host_we / run are flops: they choose who owns the macro
    wire [5:0]  a = run ? addr[5:0] : nb_addr;
    wire [31:0] d = run ? wdata : nb_wdata;
    wire [1:0]  w = run ? we & {2{!addr[6]}} : {2{nb_we | host_we}};
    RM_IHPSG13_1P_64x16_c2 sram_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[0]), .A_REN(!w[0]), .A_ADDR(a), .A_DIN(d[15:0]),  .A_DLY(1'b1), .A_DOUT(q[15:0]));
    RM_IHPSG13_1P_64x16_c2 sram_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[1]), .A_REN(!w[1]), .A_ADDR(a), .A_DIN(d[31:16]), .A_DLY(1'b1), .A_DOUT(q[31:16]));
    ptv_engine u (.clk(clk), .rst_n(rst_n), .run(run), .pause(pause), .step(step), .paused(paused), .mem_addr(addr), .mem_we(we), .mem_wdata(wdata), .mem_rdata(far ? nb_rdata : q), .pads(pads), .pin_val(pin_val),
        .pin_od(pin_od), .pin_dir(pin_dir), .tx_we(tx_we), .tx_data(tx_data), .tx_level(tx_level), .rx_data(rx_data), .rx_tag(rx_tag), .rx_served(rx_served), .rx_host_pop(rx_host_pop),
        .rx_level(rx_level), .flags(flags), .flag_set(flag_set), .flag_clr(flag_clr), .timebase(timebase), .irq(irq), .irq_cause(irq_cause), .halted(halted), .pc(pc));
endmodule
