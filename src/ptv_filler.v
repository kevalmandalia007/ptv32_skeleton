// Area filler for the skeleton run only (not part of the design): N lanes of a 32-bit LFSR feeding an adder.
`default_nettype none
module ptv_filler #(parameter N = 0) (input wire clk, input wire [31:0] seed, output wire [31:0] q);
  genvar i;
  wire [31:0] acc [0:N];
  assign acc[0] = seed;
  generate for (i = 0; i < N; i = i + 1) begin : lane
    reg [31:0] l, s;
    always @(posedge clk) begin
      l <= {l[30:0], l[31] ^ l[21] ^ l[1] ^ l[0]} ^ acc[i];
      s <= s + (l ^ {l[15:0], l[31:16]});
    end
    assign acc[i + 1] = s;
  end endgenerate
  assign q = acc[N];
endmodule
