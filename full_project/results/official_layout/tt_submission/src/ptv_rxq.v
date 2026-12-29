// RX FIFO, two words, each with a destination tag: [3:0] engines still to be served, [4] host still to read (D49).
// A word leaves when its tag is empty.
`default_nettype none
module ptv_rxq (
    input  wire        clk, rst_n, push,            // push only when not full
    input  wire [31:0] din,
    input  wire [4:0]  dtag,
    input  wire [3:0]  served,
    input  wire        host_pop,
    output wire [31:0] q,
    output wire [4:0]  tag,
    output reg  [1:0]  level
);
    reg        rp;
    reg  [4:0] t0, t1;
    wire       wp   = rp ^ level[0];
    wire       ne   = |level;
    wire [4:0] left = tag & ~{host_pop, served};
    wire       pop  = ne & left == 5'd0;
    wire [31:0] m0, m1;
    ptv_reg #(.W(32)) u_m0 (.clk(clk), .rst_n(rst_n), .en(push & !wp), .d(din), .q(m0));
    ptv_reg #(.W(32)) u_m1 (.clk(clk), .rst_n(rst_n), .en(push &  wp), .d(din), .q(m1));
    assign q   = rp ? m1 : m0;
    assign tag = (rp ? t1 : t0) & {5{ne}};          // an empty queue asks for nothing
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin rp <= 1'b0; level <= 2'd0; t0 <= 5'd0; t1 <= 5'd0; end
        else begin
            rp    <= rp ^ pop;
            level <= level + {1'b0, push} - {1'b0, pop};
            if (push & !wp) t0 <= dtag; else if (ne & !rp) t0 <= left;
            if (push &  wp) t1 <= dtag; else if (ne &  rp) t1 <= left;
        end
endmodule
`default_nettype wire
