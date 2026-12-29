// Filter: follows a level after exactly 4 equal samples, never earlier; owner selection against a plain table.
module p_pads (input wire clk, input wire [7:0] ui, uio, input wire miso, input wire [31:0] owner, input wire [63:0] val, od, input wire [31:0] dir);
    wire [23:0] f_s1; wire [23:0] f_s2;
    wire [7:0] f_q; wire [15:0] f_n;
    reg rst_n = 0; always @(posedge clk) rst_n <= 1;
    wire [7:0] uo, out, oe; wire [23:0] pads; integer p; reg [2:0] same [0:7]; reg [7:0] lvl, q; reg [23:0] s; reg ok = 0;
    ptv_pads d (.f_q(f_q), .f_n(f_n), .f_s1(f_s1), .f_s2(f_s2), .clk(clk), .rst_n(rst_n), .ui_in(ui), .uio_in(uio), .uo_out(uo), .uio_out(out), .uio_oe(oe), .miso(miso), .owner(owner), .val(val), .od(od), .dir(dir), .pads(pads));
    wire [15:0] v [0:3], o [0:3]; wire [7:0] di [0:3]; genvar g; generate for (g = 0; g < 4; g = g + 1) begin assign v[g] = val[16*g +: 16]; assign o[g] = od[16*g +: 16]; assign di[g] = dir[8*g +: 8]; end endgenerate
    reg [1:0] w; reg [7:0] raw; always @* raw = f_s2[12:5];
    always @(posedge clk) begin
        ok <= rst_n; s <= {miso, ui[7:5], uo[6:0], uio, ui[4:0]};
        for (p = 0; p < 8; p = p + 1) if (!rst_n) begin q[p] <= 0; same[p] <= 0; end
            else if (raw[p] == q[p]) same[p] <= 0; else if (same[p] == 3) begin q[p] <= raw[p]; same[p] <= 0; end else same[p] <= same[p] + 1;
        if (rst_n) begin
            for (p = 0; p < 15; p = p + 1) begin w = owner >> 2*p;
                if (p < 8) begin assert (oe[p] == (o[w][p] ? !v[w][p] : di[w][p])); if (oe[p]) assert (out[p] == (o[w][p] ? 1'b0 : v[w][p])); end else assert (uo[p-8] == (v[w][p] & !o[w][p])); end
            for (p = 0; p < 8; p = p + 1) begin if (ok) begin assert (pads[5+p] == (owner[30 + (p >= 4)] ? q[p] : raw[p])); assert (q[p] == f_q[p]); assert (same[p] == ((f_n >> 2*p) & 3)); end end
            assert (pads[4:0] == f_s2[4:0] & pads[23:13] == f_s2[23:13]); if (ok) assert (f_s1 == s); assert (uo[7] == miso);
        end
    end
endmodule
