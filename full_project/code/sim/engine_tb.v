// Engine plus a behavioural 128 x 32 memory (own SRAM pair + borrowed pair). Driven from cosim.cpp.
module engine_tb (
    input  wire clk, rst_n, run, pause, step, tx_we, rx_host_pop, input wire [23:0] pads, input wire [31:0] tx_data, input wire [3:0] rx_served,
    input  wire [7:0] flags, input wire [47:0] timebase,
    output wire [15:0] pin_val, pin_od, output wire [7:0] pin_dir, output wire [1:0] tx_level, rx_level, output wire [31:0] rx_data, output wire [4:0] rx_tag,
    output wire [7:0] flag_set, flag_clr, output wire irq, output wire [2:0] irq_cause, output wire halted, paused, output wire [6:0] pc
);
    wire [6:0] a; wire [1:0] we; wire [31:0] wd; reg [31:0] rd;
    reg [31:0] mem [0:127] /*verilator public_flat_rw*/;
    always @(posedge clk) begin
        if (we == 0) rd <= mem[a]; else rd <= 32'hDEADBEEF;      // a write clock returns nothing useful
        if (we[0]) mem[a][15:0]  <= wd[15:0];
        if (we[1]) mem[a][31:16] <= wd[31:16];
    end
    ptv_engine dut (.clk(clk), .rst_n(rst_n), .run(run), .pause(pause), .step(step), .paused(paused), .mem_addr(a), .mem_we(we), .mem_wdata(wd), .mem_rdata(rd), .pads(pads), .pin_val(pin_val),
        .pin_od(pin_od), .pin_dir(pin_dir), .tx_we(tx_we), .tx_data(tx_data), .tx_level(tx_level), .rx_data(rx_data), .rx_tag(rx_tag), .rx_served(rx_served),
        .rx_host_pop(rx_host_pop), .rx_level(rx_level), .flags(flags), .flag_set(flag_set), .flag_clr(flag_clr), .timebase(timebase), .irq(irq),
        .irq_cause(irq_cause), .halted(halted), .pc(pc));
endmodule
