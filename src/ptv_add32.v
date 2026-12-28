// 32-bit adder with carry-in, Sklansky prefix tree (5 levels). The first-level terms are also the AND and XOR results of the ALU.
//
// The sum is the slowest path of the engine: SRAM, decode, operands, adder, register. An area-driven synthesis recipe turns
// any description of the tree back into a ripple of about 6 ns, so for the chip (PTV_CELLS) the carry cells are placed by
// hand: AND-OR-INVERT and OR-AND-INVERT gates in turn, an inverter only where two inputs of a node differ in polarity.
`default_nettype none
module ptv_add32 (
    input  wire [31:0] a, b,
    input  wire        ci,
    output wire [31:0] sum, and_, xor_
);
    assign and_ = a & b;
    assign xor_ = a ^ b;

    wire [31:0] g [0:5];                                // generate / propagate of the block that ends at bit i, after each level
    wire [31:0] p [0:5];
    assign g[0] = {and_[31:1], and_[0] | (ci & xor_[0])};
    assign p[0] = xor_;

    // a node is inverted once per merge it went through
    function integer merges(input integer bit_, input integer levels);
        integer k;
        begin
            merges = 0;
            for (k = 0; k < levels; k = k + 1) merges = merges + ((bit_ >> k) & 1);
        end
    endfunction

    genvar l, i;
    generate
        for (l = 0; l < 5; l = l + 1) begin : level
            for (i = 0; i < 32; i = i + 1) begin : bit_
                if ((i >> l) & 1) begin : merge
                    localparam integer J = ((i >> l) << l) - 1;             // top bit of the block below
                    localparam LOW  = merges(i, l) & 1;                     // polarity of this input, and of the block below
                    localparam FLIP = LOW != (merges(J, l) & 1);
                    ptv_carry #(.LOW(LOW), .FLIP(FLIP), .LAST(i >> (l + 1) == 0)) u (.g(g[l][i]), .p(p[l][i]), .g_low(g[l][J]), .p_low(p[l][J]),
                        .g_out(g[l+1][i]), .p_out(p[l+1][i]));
                end else begin : pass
                    assign g[l+1][i] = g[l][i];
                    assign p[l+1][i] = p[l][i];
                end
            end
        end
    endgenerate

    wire [31:0] carry;
    generate for (i = 0; i < 32; i = i + 1) begin : pol assign carry[i] = g[5][i] ^ (merges(i, 5) & 1); end endgenerate
    assign sum = xor_ ^ {carry[30:0], ci};
endmodule

// One node of the tree. LOW: g and p are active low and the outputs active high, otherwise the other way round.
// FLIP: the block below comes in the opposite polarity. LAST: the block reaches bit 0, its propagate is not needed.
module ptv_carry #(parameter LOW = 0, FLIP = 0, LAST = 0) (
    input  wire g, p, g_low, p_low,
    output wire g_out, p_out
);
    wire gl, pl;
`ifdef PTV_CELLS
    generate
        if (FLIP) begin : inv
            sg13cmos5l_inv_1 u_g (.A(g_low), .Y(gl));
            if (LAST) begin : t assign pl = 1'b0; end
            else      begin : t sg13cmos5l_inv_1 u_p (.A(p_low), .Y(pl)); end
        end else begin : same
            assign gl = g_low;
            assign pl = p_low;
        end
        if (LOW) begin : oai
            sg13cmos5l_o21ai_1 u_g (.A1(p), .A2(gl), .B1(g), .Y(g_out));
            if (LAST) begin : t assign p_out = 1'b0; end
            else      begin : t sg13cmos5l_nor2_1 u_p (.A(p), .B(pl), .Y(p_out)); end
        end else begin : aoi
            sg13cmos5l_a21oi_1 u_g (.A1(p), .A2(gl), .B1(g), .Y(g_out));
            if (LAST) begin : t assign p_out = 1'b0; end
            else      begin : t sg13cmos5l_nand2_1 u_p (.A(p), .B(pl), .Y(p_out)); end
        end
    endgenerate
`else
    assign gl = g_low ^ (FLIP != 0);
    assign pl = p_low ^ (FLIP != 0);
    assign g_out = LOW ? !((p | gl) & g) : !((p & gl) | g);
    assign p_out = LOW ? !(p | pl)       : !(p & pl);
`endif
endmodule
`default_nettype wire
