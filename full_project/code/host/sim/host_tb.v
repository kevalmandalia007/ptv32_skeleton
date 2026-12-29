// Host block + bus + the engines' real FIFOs; engines themselves are random stimulus. Lock-step with sim/model.py.
module host_tb (
    input  wire clk, rst_n, input wire cs, sck, mosi, output wire miso,
    input  wire [3:0] push, eat, input wire [31:0] din0, din1, din2, din3, input wire [19:0] dtag, input wire [3:0] irq, halted, paused, input wire [11:0] cause, input wire [27:0] pc, input wire clash,
    input  wire [7:0] fset, fclr,
    output wire [3:0] run, pause, step, on, mem_we, output wire [5:0] mem_addr, output wire [31:0] owner, bus, output wire [7:0] flags, txl, rxl, output wire [19:0] tags, output wire [31:0] tx0, tx1, tx2, tx3
);
    wire [127:0] rx, hd; wire [31:0] din [0:3]; wire [3:0] room, bus_to; wire [15:0] served; wire overrun, h_word, h_push, h_pop; wire [1:0] h_eng; wire [31:0] h_data, rx_sel;
    assign din[0] = din0, din[1] = din1, din[2] = din2, din[3] = din3; assign {tx3, tx2, tx1, tx0} = hd;
    ptv_host host (.clk(clk), .rst_n(rst_n), .cs(cs), .sck(sck), .mosi(mosi), .miso(miso), .h_word(h_word), .h_push(h_push), .h_pop(h_pop), .h_eng(h_eng), .h_data(h_data), .rx_sel(rx_sel), .room(room), .overrun(overrun),
        .mem_we(mem_we), .mem_addr(mem_addr), .mem_clash(clash), .run(run), .pause(pause), .step(step), .on(on), .irq(irq), .halted(halted), .paused(paused), .rx_word({tags[19], tags[14], tags[9], tags[4]}), .irq_cause(cause), .pc(pc),
        .tx_level(txl), .owner(owner), .flag_set(fset), .flag_clr(fclr), .flags(flags));
    ptv_bus  xbus (.clk(clk), .rst_n(rst_n), .rx_data(rx), .rx_tag(tags), .tx_level(txl), .h_word(h_word), .h_push(h_push), .h_pop(h_pop), .h_eng(h_eng), .h_data(h_data), .rx_sel(rx_sel), .room(room), .rx_served(served), .bus(bus), .bus_to(bus_to), .overrun(overrun));
    genvar k;
    generate for (k = 0; k < 4; k = k + 1) begin : e
        ptv_txq t (.clk(clk), .rst_n(rst_n), .we(bus_to[k]), .reverse(1'b0), .din(bus), .pop_head(eat[k] & |txl[2*k +: 2]), .pop_refill(1'b0), .head(hd[32*k +: 32]), .refill(), .level(txl[2*k +: 2]));
        ptv_rxq r (.clk(clk), .rst_n(rst_n), .push(push[k] & !rxl[2*k + 1]), .din(din[k]), .dtag(dtag[5*k +: 5]), .served(served[4*k +: 4]), .host_pop(h_pop & h_eng == k), .q(rx[32*k +: 32]), .tag(tags[5*k +: 5]), .level(rxl[2*k +: 2]));
    end endgenerate
endmodule
