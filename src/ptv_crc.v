// CRC unit in the shift path, any polynomial up to 32 bits. It always shifts right, so CRC_VAL[0] is the next bit on the wire;
// MSB-first CRCs use the bit-reversed polynomial.
//
// The register works at one bit per clock. A field of n bits is XORed in at once and then shifted n times: a data bit waits,
// untouched except by the feedback it would have met anyway, until it reaches bit 0. No serialiser is needed.
`default_nettype none
module ptv_crc (
    input  wire        clk, rst_n,
    input  wire        feed,            // only when not busy
    input  wire [4:0]  n,               // 0 = 32
    input  wire [31:0] data,            // field, bits above n are 0
    input  wire        poly_we, load, preset, ones,
    input  wire [31:0] wdata,
    output wire [31:0] crc,
    output wire        busy
);
    wire [31:0] poly;
    ptv_reg #(.W(32)) u_poly (.clk(clk), .rst_n(rst_n), .en(poly_we), .d(wdata), .q(poly));

    // start value: 0, or ones over the width of the CRC (every bit at or below the top bit of the polynomial)
    wire [31:0] width;
    assign width[31] = poly[31];
    genvar i;
    generate for (i = 0; i < 31; i = i + 1) begin : w assign width[i] = poly[i] | width[i+1]; end endgenerate

    // counts ~n up to 30: one step is done in the clock of the feed itself
    reg  [4:0]  cnt;
    assign busy = cnt != 5'd30;
    wire [31:0] v    = crc ^ (data & {32{feed}});
    wire [31:0] step = {1'b0, v[31:1]} ^ (poly & {32{v[0]}});
    wire [31:0] next = load ? wdata : preset ? width & {32{ones}} : step;
    ptv_reg #(.W(32)) u_crc (.clk(clk), .rst_n(rst_n), .en(feed | busy | load | preset), .d(next), .q(crc));
    always @(posedge clk or negedge rst_n)
        if (!rst_n)    cnt <= 5'd30;
        else if (feed) cnt <= ~n;
        else if (busy) cnt <= cnt + 5'd1;
endmodule
`default_nettype wire
