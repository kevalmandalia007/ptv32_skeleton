// Pad side of the chip: input synchronisers, spike filter on uio, owner and open-drain selection.
// The pin latches of the engines are the output flops (D65): behind them only static selection.
// Filter: a level is taken over after 4 equal clocks, so spikes up to 50 ns vanish (I2C fast mode); it adds 4 clocks of delay.
`default_nettype none
module ptv_pads (
    input  wire        clk, rst_n,
    input  wire [7:0]  ui_in, uio_in,
    output wire [7:0]  uo_out, uio_out, uio_oe,
    input  wire        miso,
    input  wire [31:0] owner,
    input  wire [63:0] val, od,             // 16 per engine: {P23, P19..P5}
    input  wire [31:0] dir,                 // 8 per engine: P12..P5
    output wire [23:0] pads                 // what engines and host block see
);
    wire [14:0] out;
    reg  [23:0] s1, s2;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin s1 <= 24'h400000; s2 <= 24'h400000; end       // chip select high
        else begin s1 <= {miso, ui_in[7:5], out[14:8], uio_in, ui_in[4:0]}; s2 <= s1; end
    genvar p;
    generate
        for (p = 0; p < 15; p = p + 1) begin : o
            wire [1:0] w = owner[2*p +: 2];
            wire       v = val[{w, 4'd0} + p], d = od[{w, 4'd0} + p];
            assign out[p] = v & !d;
            if (p < 8) begin : b
                assign uio_out[p] = out[p];
                assign uio_oe[p]  = d ? !v : dir[{w, 3'd0} + p];
            end
        end
        for (p = 0; p < 8; p = p + 1) begin : f
            reg [1:0] n;
            reg       q;
            wire      x = s2[5 + p] ^ q;
            always @(posedge clk or negedge rst_n)
                if (!rst_n) begin n <= 2'd0; q <= 1'b0; end
                else begin n <= x ? n + 2'd1 : 2'd0; q <= q ^ (x & (&n)); end
            assign pads[5 + p] = owner[30 + p/4] ? q : s2[5 + p];
        end
    endgenerate
    assign uo_out = {miso, out[14:8]};
    assign pads[4:0]   = s2[4:0];
    assign pads[23:13] = s2[23:13];
endmodule
`default_nettype wire
