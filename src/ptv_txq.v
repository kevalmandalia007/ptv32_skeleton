// TX FIFO, two words. "head" feeds an OUT that finds the OSR empty; "refill" is the word that goes into the OSR and is the
// second one when head is used in the same clock, so an OUT of a whole word can take two words at once.
// Bit reversal for MSB-first protocols is done on the way in, which keeps it out of the read path.
`default_nettype none
module ptv_txq (
    input  wire        clk, rst_n, we, reverse,
    input  wire [31:0] din,
    input  wire        pop_head, pop_refill,
    output wire [31:0] head, refill,
    output reg  [1:0]  level
);
    reg  rp;
    wire wp = rp ^ level[0];
    wire wr = we & !level[1];                       // a write to a full FIFO is dropped, never corrupts it
    wire [31:0] din_r, d, m0, m1;
    genvar i;
    generate for (i = 0; i < 32; i = i + 1) begin : rev assign din_r[i] = din[31 - i]; end endgenerate
    assign d = reverse ? din_r : din;
    ptv_reg #(.W(32)) u_m0 (.clk(clk), .rst_n(rst_n), .en(wr & !wp), .d(d), .q(m0));
    ptv_reg #(.W(32)) u_m1 (.clk(clk), .rst_n(rst_n), .en(wr &  wp), .d(d), .q(m1));
    assign head   = rp ? m1 : m0;
    assign refill = (rp ^ pop_head) ? m1 : m0;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin rp <= 1'b0; level <= 2'd0; end
        else begin
            rp    <= rp ^ pop_head ^ pop_refill;
            level <= level + {1'b0, wr} - {1'b0, pop_head} - {1'b0, pop_refill};
        end
endmodule
`default_nettype wire
