`timescale 1ns/1ps
// RTL and gate netlist side by side: same programs, same random inputs, all outputs compared before every clock edge.
module gate_tb;
    parameter EP = 100, LEN = 600;
    reg clk = 0, rst_n = 0, run = 0, pause = 0, step = 0, tx_we = 0, pop = 0; always #8.3335 clk = ~clk;
    reg [23:0] pads = 0; reg [31:0] txd = 0; reg [3:0] served = 0; reg [7:0] flags = 0; reg [47:0] tb = 0;
    reg [31:0] img [0:256*EP-1];
    wire [255:0] o [0:1]; wire [6:0] a [0:1]; wire [1:0] we [0:1]; wire [31:0] wd [0:1]; reg [31:0] rd [0:1]; reg [31:0] m0 [0:127], m1 [0:127];
    wire [1:0] tl; wire [4:0] tag;
`define PORTS(k) .clk(clk), .rst_n(rst_n), .run(run), .pause(pause), .step(step), .paused(o[k][109]), .mem_addr(a[k]), .mem_we(we[k]), .mem_wdata(wd[k]), .mem_rdata(rd[k]), .pads(pads), .tx_we(tx_we), .tx_data(txd), .rx_served(served), .rx_host_pop(pop), .flags(flags), .timebase(tb), \
    .pin_val(o[k][15:0]), .pin_od(o[k][31:16]), .pin_dir(o[k][39:32]), .tx_level(o[k][41:40]), .rx_level(o[k][43:42]), .rx_data(o[k][75:44]), .rx_tag(o[k][80:76]), .flag_set(o[k][88:81]), .flag_clr(o[k][96:89]), .irq(o[k][97]), .irq_cause(o[k][100:98]), .halted(o[k][101]), .pc(o[k][108:102])
    ptv_engine     rtl  (`PORTS(0));
    ptv_engine_net gate (`PORTS(1));
    assign o[0][255:110] = 0, o[1][255:110] = 0;
    always @(posedge clk) begin
        rd[0] <= m0[a[0]]; rd[1] <= m1[a[1]];
        if (we[0][0]) m0[a[0]][15:0] <= wd[0][15:0]; if (we[0][1]) m0[a[0]][31:16] <= wd[0][31:16];
        if (we[1][0]) m1[a[1]][15:0] <= wd[1][15:0]; if (we[1][1]) m1[a[1]][31:16] <= wd[1][31:16];
    end
    integer ep, i, t, err = 0, n = 0, unknown = 0; reg [2:0] act;
    task load(input integer b); for (i = 0; i < 128; i = i + 1) begin m0[i] = img[b+i]; m1[i] = img[b+i]; end endtask
    task check; begin n = n + 1; if (^o[1][109:0] === 1'bx || ^a[1] === 1'bx || ^we[1] === 1'bx) begin unknown = unknown + 1; end if (o[0] !== o[1] || a[0] !== a[1] || we[0] !== we[1] || (we[0] != 0 && wd[0] !== wd[1])) begin err = err + 1; if (err < 5) $display("ep %0d t %0d: rtl %h gate %h  addr %h %h we %b %b", ep, t, o[0][108:0], o[1][108:0], a[0], a[1], we[0], we[1]); end end endtask
    initial begin
        $readmemh("img.hex", img);
        for (ep = 0; ep < EP; ep = ep + 1) begin
            @(negedge clk); rst_n = 0; run = 0; tx_we = 0; pop = 0; load(256*ep); @(negedge clk); @(negedge clk); rst_n = 1; run = 1; pause = 0; act = $random;
            for (t = 0; t < 90; t = t + 1) begin @(negedge clk); check; end
            run = 0; @(negedge clk); load(256*ep+128); @(negedge clk); run = 1;
            for (t = 0; t < LEN; t = t + 1) begin
                @(posedge clk); #1.5; tb = tb + 1; if ($random % 16 == 0) tb = {tb[47:32], 32'hFFFFFFF0};
                if (ep % 4 == 3) begin if ($random % 32 == 0) pause = !pause; step = $random % 8 == 0; end
                if (act[0] || $random % 8 == 0) pads = pads ^ (24'd1 << ($random & 31)); if ($random % 32 == 0) pads = $random; flags = ($random % 8 == 0) ? $random : flags;
                txd = ($random % 3 == 0) ? {27'd0, 5'($random)} : $random; tx_we = (act[1] || $random % 8 == 0) && !o[0][41]; pop = o[0][80] && (act[2] || $random % 8 == 0); served = $random & o[0][79:76];
                @(negedge clk); check;
            end
        end
        $display("%0d clocks compared, %0d differences, %0d with an unknown output", n, err, unknown); $finish;
    end
endmodule
