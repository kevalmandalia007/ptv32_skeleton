// The one 32-bit bus of the chip: words between engines (ptv_link), words from the host to TX FIFOs and program memory.
// Whatever is taken in one clock is on "bus" in the next; bus_to says which TX FIFOs write it. The same selector in front of
// it hands RX words to the host. The host needs one clock per word ("hold"), engines use all others.
`default_nettype none
module ptv_bus (
    input  wire         clk, rst_n,
    input  wire [127:0] rx_data,            // head of every RX FIFO
    input  wire [19:0]  rx_tag,
    input  wire [7:0]   tx_level,
    input  wire         h_word, h_push,     // host word complete; it goes into the TX FIFO of engine h_eng
    input  wire         h_pop,              // host takes the RX head of engine h_eng in this clock
    input  wire [1:0]   h_eng,
    input  wire [31:0]  h_data,
    output wire [31:0]  rx_sel,
    output wire [3:0]   room,
    output wire [15:0]  rx_served,          // per engine, [3:0] destinations served in this clock
    output reg  [31:0]  bus,
    output reg  [3:0]   bus_to,
    output wire         overrun             // a word meets a full TX FIFO, which drops it
);
    wire [1:0] src;
    wire [3:0] dst, full;
    wire       hold = h_word | h_pop;
    ptv_link u_link (.clk(clk), .rst_n(rst_n), .tags(rx_tag), .room(room), .hold(hold), .src(src), .go(), .dst(dst));
    genvar k;
    generate for (k = 0; k < 4; k = k + 1) begin : e
        assign full[k] = tx_level[2*k + 1];
        assign room[k] = !(full[k] | (tx_level[2*k] & bus_to[k]));       // the word under way counts
        assign rx_served[4*k +: 4] = dst & {4{src == k}};
    end endgenerate
    wire [1:0] pick = hold ? h_eng : src;
    assign rx_sel  = rx_data[32*pick +: 32];
    assign overrun = |(bus_to & full);
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin bus <= 32'd0; bus_to <= 4'd0; end
        else begin
            bus    <= h_word ? h_data : rx_sel;
            bus_to <= dst | ({3'd0, h_push} << h_eng);
        end
endmodule
`default_nettype wire
