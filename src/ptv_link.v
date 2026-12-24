`default_nettype none
// Engine link (D49). RX queue whose words carry a destination tag: [3:0] engines still to be served, [4] host still to read.
module ptv_rxq #(parameter AW = 1) (input wire clk, rst_n, push, input wire [31:0] din, input wire [4:0] dtag,
    input wire [3:0] served, input wire host_pop, output wire [31:0] q, output wire [4:0] tag, output wire full, output wire [AW:0] lvl);
  reg [31:0] m [0:(1<<AW)-1]; reg [4:0] t [0:(1<<AW)-1]; reg [AW:0] w, r;
  wire ne = w != r; assign lvl = w - r; assign full = lvl[AW]; assign q = m[r[AW-1:0]];
  assign tag = ne ? t[r[AW-1:0]] : 5'd0;                       // an empty queue asks for nothing
  wire [4:0] left = tag & ~{host_pop, served}; wire pop = ne & (left == 5'd0);
  always @(posedge clk) begin
    if (ne) t[r[AW-1:0]] <= left;
    if (push) begin m[w[AW-1:0]] <= din; t[w[AW-1:0]] <= dtag; end   // pushed only when !full, so never into the head slot
    if (!rst_n) begin w <= 0; r <= 0; end else begin if (push) w <= w + 1'b1; if (pop) r <= r + 1'b1; end
  end
endmodule

// Arbiter: one source per clock, round robin. Serves every destination that has room; the rest of the mask waits in the tag.
module ptv_link(input wire clk, rst_n, input wire [19:0] tags, input wire [3:0] room, input wire hold,
                output wire [1:0] src, output wire go, output wire [3:0] dst);
  reg [1:0] last; wire [3:0] ok; genvar g;
  generate for (g = 0; g < 4; g = g + 1) begin : k assign ok[g] = |(tags[5*g +: 4] & room); end endgenerate
  wire [1:0] a = last + 2'd1, b = last + 2'd2, c = last + 2'd3;
  assign src = ok[a] ? a : ok[b] ? b : ok[c] ? c : last;
  assign go = ~hold & |ok; assign dst = go ? tags[5*src +: 4] & room : 4'd0;
  always @(posedge clk) if (!rst_n) last <= 2'd0; else if (go) last <= src;
endmodule
