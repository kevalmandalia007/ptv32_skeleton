// Bus with real FIFOs, any engines, any host: no word is lost, doubled or sent astray.
module p_bus (input wire clk, input wire [3:0] push, eat, input wire [127:0] din, input wire [19:0] dtag, input wire h_word, h_push, h_pop, input wire [1:0] h_eng, input wire [31:0] h_data);
    reg rst_n = 0; always @(posedge clk) rst_n <= 1;
    wire [127:0] rx; wire [19:0] tag; wire [7:0] txl, rxl; wire [31:0] rx_sel, bus; wire [3:0] room, bus_to; wire [15:0] served; wire overrun; genvar k; integer i;
    always @* begin assume (!h_push | h_word); assume (!(h_word & h_pop)); end                              // both hold in ptv_hlink: done and load are at least one edge apart
    ptv_bus d (.clk(clk), .rst_n(rst_n), .rx_data(rx), .rx_tag(tag), .tx_level(txl), .h_word(h_word), .h_push(h_push), .h_pop(h_pop), .h_eng(h_eng), .h_data(h_data), .rx_sel(rx_sel), .room(room), .rx_served(served), .bus(bus), .bus_to(bus_to), .overrun(overrun));
    generate for (k = 0; k < 4; k = k + 1) begin : e
        ptv_txq t (.clk(clk), .rst_n(rst_n), .we(bus_to[k]), .reverse(1'b0), .din(bus), .pop_head(eat[k] & |txl[2*k +: 2]), .pop_refill(1'b0), .head(), .refill(), .level(txl[2*k +: 2]));
        ptv_rxq r (.clk(clk), .rst_n(rst_n), .push(push[k] & !rxl[2*k+1]), .din(din[32*k +: 32]), .dtag(dtag[5*k +: 5]), .served(served[4*k +: 4]), .host_pop(h_pop & h_eng == k), .q(rx[32*k +: 32]), .tag(tag[5*k +: 5]), .level(rxl[2*k +: 2]));
        always @(posedge clk) if (rst_n) begin assert (txl[2*k +: 2] != 3); assert (rxl[2*k +: 2] != 3); assert ((served[4*k +: 4] & ~tag[5*k +: 4]) == 0); assert ((served[4*k +: 4] & ~room) == 0); end
    end endgenerate
    reg [3:0] exp_to = 0; reg [31:0] exp_w = 0; reg host = 0; wire [3:0] all = served[3:0] | served[7:4] | served[11:8] | served[15:12];
    always @(posedge clk) if (rst_n) begin
        exp_to <= h_push ? 4'd1 << h_eng : all; host <= h_push; exp_w <= h_word ? h_data : served[3:0] != 0 ? rx[31:0] : served[7:4] != 0 ? rx[63:32] : served[11:8] != 0 ? rx[95:64] : rx[127:96];
        assert (bus_to == exp_to); if (exp_to != 0) assert (bus == exp_w);                                  // what was served arrives, and nothing else
        assert ((|served[3:0]) + (|served[7:4]) + (|served[11:8]) + (|served[15:12]) <= 1);                 // one sender per clock
        if (h_word | h_pop) assert (served == 0); if (h_pop) assert (rx_sel == rx[32*h_eng +: 32]);
        if (overrun) assert (host);                                                                          // only the host can meet a full FIFO
    end else begin exp_to <= 0; host <= 0; end
endmodule
