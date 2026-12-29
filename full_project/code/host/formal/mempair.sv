// Memory pair, one arbitrary word followed through all time. As long as no clash is reported, every access does what its owner meant.
module p_mempair (input wire clk, input wire [1:0] run, halted, input wire [13:0] addr, input wire [3:0] we, input wire [63:0] wdata, input wire [1:0] h_we, input wire [5:0] h_addr, input wire [31:0] h_data, input wire [63:0] junk);
    (* anyconst *) wire [6:0] W;                                       // [6] memory, [5:0] word
    reg rst_n = 0; always @(posedge clk) rst_n <= 1;
    wire [63:0] rdata, sw; reg [63:0] sr; wire clash; wire [11:0] sa; wire [3:0] swe; integer m, e;
    ptv_mempair d (.clk(clk), .rst_n(rst_n), .run(run), .halted(halted), .addr(addr), .we(we), .wdata(wdata), .rdata(rdata), .h_we(h_we), .h_addr(h_addr), .h_data(h_data), .clash(clash), .s_addr(sa), .s_we(swe), .s_wdata(sw), .s_rdata(sr));
    reg [31:0] real_w, want; reg init = 0, dirty = 0;                  // dirty: a clash has been reported, or is about to be
    reg go = 0; reg [1:0] run_was = 0; reg [1:0] hit = 0; reg [31:0] seen = 0;
    wire [1:0] far = {addr[13], addr[6]};
    // D75: a word that halts its engine computes some address, but nobody uses what comes back: "halted" one clock after the access takes the hit back.
    wire bad_h = (h_we[0] & (run[0] | far[1])) | (h_we[1] & (run[1] | far[0])); wire [1:0] bad_f = {far[1] & run[0], far[0] & run[1]};
    reg bad_h_was = 0; reg [1:0] bad_f_was = 0, we_was = 0; wire bad_was = bad_h_was | (|(bad_f_was & ~halted)); wire dirt = dirty | (go & bad_was);
    always @(posedge clk) begin
        if (!rst_n) begin assume (run == 0); assume (h_we == 0); end
        assume (!(h_we[0] & h_we[1])); for (e = 0; e < 2; e = e + 1) if (!run[e]) begin assume (we[2*e +: 2] == 0); if (!run_was[e] | !go) assume (addr[7*e +: 7] == 0); end      // a stopped engine, proven in stopped.sv: no write, address 0 from the second clock
        for (m = 0; m < 2; m = m + 1) begin
            sr[32*m +: 32] <= swe[2*m +: 2] != 0 ? junk[32*m +: 32] : {m[0], sa[6*m +: 6]} == W ? real_w : junk[32*m +: 32];
            if ({m[0], sa[6*m +: 6]} == W) begin if (swe[2*m]) real_w[15:0] <= sw[32*m +: 16]; if (swe[2*m+1]) real_w[31:16] <= sw[32*m+16 +: 16]; end
        end
        for (e = 0; e < 2; e = e + 1) if ({far[e] ^ e[0], addr[7*e +: 6]} == W & run[e]) begin if (we[2*e]) want[15:0] <= wdata[32*e +: 16]; if (we[2*e+1]) want[31:16] <= wdata[32*e+16 +: 16]; end
        for (m = 0; m < 2; m = m + 1) if (h_we[m] & {m[0], h_addr} == W) want <= h_data;
        for (e = 0; e < 2; e = e + 1) hit[e] <= rst_n & run[e] & {far[e] ^ e[0], addr[7*e +: 6]} == W & we[2*e +: 2] == 0; seen <= want;
        go <= rst_n; bad_h_was <= bad_h; bad_f_was <= bad_f; we_was <= {|we[3:2], |we[1:0]}; run_was <= run;
        assume ((halted & we_was) == 0);                                   // an engine that halts did not write in the clock before: proven in stopped.sv
        if (!init) begin assume (real_w == want); init <= 1; end
        if (rst_n) dirty <= dirt;
        if (rst_n) begin
            if (!dirt & init) begin assert (real_w == want); for (e = 0; e < 2; e = e + 1) if (hit[e] & !halted[e]) assert (rdata[32*e +: 32] == seen); end
            if (clash & run == run_was) assert (dirt | !go); if (go & run == run_was) assert (clash == bad_was);
        end
    end
endmodule
