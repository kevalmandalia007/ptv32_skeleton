// The chip without its memories: four engines, bus, host block, program memory ports, flags, time base, pads.
// Wiring only, apart from the reset synchroniser and the time base. The memories (64 x 32, one per engine) connect to s_*.
`default_nettype none
module ptv_core (
    input  wire         clk, rst_n,          // rst_n straight from the pad
    input  wire [7:0]   ui_in, uio_in,
    output wire [7:0]   uo_out, uio_out, uio_oe,
    output wire [23:0]  s_addr,
    output wire [7:0]   s_we,                // {high half, low half} per memory
    output wire [127:0] s_wdata,
    input  wire [127:0] s_rdata
);
    reg [1:0] rs;                            // assert at once, release on the clock
    always @(posedge clk or negedge rst_n) if (!rst_n) rs <= 2'b00; else rs <= {rs[0], 1'b1};
    wire rn = rs[1];
    reg [47:0] tb;
    always @(posedge clk or negedge rn) if (!rn) tb <= 48'd0; else tb <= tb + 48'd1;

    wire [23:0]  pads;
    wire [31:0]  owner, dir, bus, h_data, rx_sel, fset, fclr;
    wire [63:0]  val, od;
    wire [127:0] rx, mwd, mrd;
    wire [27:0]  maddr, pc;
    wire [19:0]  tags;
    wire [15:0]  served;
    wire [11:0]  cause;
    wire [7:0]   mwe, txl, flags;
    wire [5:0]   h_addr;
    wire [3:0]   run, pause, step, on, irq, halted, paused, room, bus_to, h_we;
    wire [1:0]   h_eng, clash;
    wire         miso, h_word, h_push, h_pop, overrun;
    wire [3:0]   rx_word = {tags[19], tags[14], tags[9], tags[4]};

    ptv_pads u_pads (.clk(clk), .rst_n(rn), .ui_in(ui_in), .uio_in(uio_in), .uo_out(uo_out), .uio_out(uio_out), .uio_oe(uio_oe), .miso(miso), .owner(owner), .val(val), .od(od), .dir(dir), .pads(pads));
    ptv_host u_host (.clk(clk), .rst_n(rn), .cs(pads[22]), .sck(pads[21]), .mosi(pads[20]), .miso(miso), .h_word(h_word), .h_push(h_push), .h_pop(h_pop), .h_eng(h_eng), .h_data(h_data), .rx_sel(rx_sel), .room(room), .overrun(overrun),
        .mem_we(h_we), .mem_addr(h_addr), .mem_clash(|clash), .run(run), .pause(pause), .step(step), .on(on), .irq(irq), .halted(halted), .paused(paused), .rx_word(rx_word), .irq_cause(cause), .pc(pc), .tx_level(txl),
        .owner(owner), .flag_set(fset[7:0] | fset[15:8] | fset[23:16] | fset[31:24]), .flag_clr(fclr[7:0] | fclr[15:8] | fclr[23:16] | fclr[31:24]), .flags(flags));
    ptv_bus  u_bus  (.clk(clk), .rst_n(rn), .rx_data(rx), .rx_tag(tags), .tx_level(txl), .h_word(h_word), .h_push(h_push), .h_pop(h_pop), .h_eng(h_eng), .h_data(h_data), .rx_sel(rx_sel), .room(room), .rx_served(served), .bus(bus), .bus_to(bus_to), .overrun(overrun));
    genvar k;
    generate
        for (k = 0; k < 4; k = k + 1) begin : e
            ptv_engine u (.clk(clk), .rst_n(on[k]), .run(run[k]), .pause(pause[k]), .step(step[k]), .paused(paused[k]),
                .mem_addr(maddr[7*k +: 7]), .mem_we(mwe[2*k +: 2]), .mem_wdata(mwd[32*k +: 32]), .mem_rdata(mrd[32*k +: 32]),
                .pads(pads), .pin_val(val[16*k +: 16]), .pin_od(od[16*k +: 16]), .pin_dir(dir[8*k +: 8]),
                .tx_we(bus_to[k]), .tx_data(bus), .tx_level(txl[2*k +: 2]), .rx_data(rx[32*k +: 32]), .rx_tag(tags[5*k +: 5]), .rx_served(served[4*k +: 4]), .rx_host_pop(h_pop & h_eng == k), .rx_level(),
                .flags(flags), .flag_set(fset[8*k +: 8]), .flag_clr(fclr[8*k +: 8]), .timebase(tb), .irq(irq[k]), .irq_cause(cause[3*k +: 3]), .halted(halted[k]), .pc(pc[7*k +: 7]));
        end
        for (k = 0; k < 2; k = k + 1) begin : m
            ptv_mempair u (.clk(clk), .rst_n(rn), .run(run[2*k +: 2]), .halted(halted[2*k +: 2]), .addr(maddr[14*k +: 14]), .we(mwe[4*k +: 4]), .wdata(mwd[64*k +: 64]), .rdata(mrd[64*k +: 64]), .h_we(h_we[2*k +: 2]), .h_addr(h_addr), .h_data(bus), .clash(clash[k]),
                .s_addr(s_addr[12*k +: 12]), .s_we(s_we[4*k +: 4]), .s_wdata(s_wdata[64*k +: 64]), .s_rdata(s_rdata[64*k +: 64]));
        end
    endgenerate
endmodule
`default_nettype wire
