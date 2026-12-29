// Register with write enable and asynchronous reset.
// With PTV_ICG the enable goes to a clock-gate cell instead of one hold multiplexer per bit; used for ASIC builds only.
`default_nettype none
module ptv_reg #(parameter W = 32, parameter [W-1:0] RST = {W{1'b0}}) (
    input  wire         clk, rst_n, en,
    input  wire [W-1:0] d,
    output reg  [W-1:0] q
);
`ifdef PTV_ICG
    localparam GATE = W >= 4;           // below that a gate is larger than the multiplexers
`else
    localparam GATE = 0;
`endif
    generate
        if (GATE) begin : gated
            wire gclk;
            ptv_clkgate u_cg (.clk(clk), .en(en), .gclk(gclk));
            always @(posedge gclk or negedge rst_n)
                if (!rst_n) q <= RST;
                else        q <= d;
        end else begin : held
            always @(posedge clk or negedge rst_n)
                if (!rst_n)  q <= RST;
                else if (en) q <= d;
        end
    endgenerate
endmodule

// Clock gate: library cell on the chip, latch model elsewhere.
module ptv_clkgate (input wire clk, en, output wire gclk);
`ifdef PTV_ICG
`ifdef SIM
    reg open;
    always @* if (!clk) open = en;
    assign gclk = clk & open;
`else
    (* keep *) sg13cmos5l_lgcp_1 u_cell (.CLK(clk), .GATE(en), .GCLK(gclk));
`endif
`else
    assign gclk = clk & en;             // not used in this configuration
`endif
endmodule
`default_nettype wire
