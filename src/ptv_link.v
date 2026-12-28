// Engine link (D49): moves RX words to the TX FIFOs of other engines over one shared 32-bit register, one word per clock.
// The arbiter goes round robin over the engines whose head word still has an engine destination with room. All destinations that
// have room are served at once, the others stay in the tag of the word. "hold": the host uses the shared register in this clock.
`default_nettype none
module ptv_link (
    input  wire        clk, rst_n,
    input  wire [19:0] tags,            // 5 bits per engine, from ptv_rxq
    input  wire [3:0]  room,            // TX FIFO can take one more word, the one under way counted
    input  wire        hold,
    output wire [1:0]  src,
    output wire        go,
    output wire [3:0]  dst
);
    reg  [1:0] last;
    wire [3:0] ok;
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : k assign ok[g] = |(tags[5*g +: 4] & room); end endgenerate
    wire [1:0] a = last + 2'd1, b = last + 2'd2, c = last + 2'd3;
    assign src = ok[a] ? a : ok[b] ? b : ok[c] ? c : last;
    assign go  = !hold & |ok;
    assign dst = go ? tags[5*src +: 4] & room : 4'd0;
    always @(posedge clk or negedge rst_n)
        if (!rst_n)  last <= 2'd0;
        else if (go) last <= src;
endmodule
`default_nettype wire
