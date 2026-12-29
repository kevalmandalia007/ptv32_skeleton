// Netlist (IHP cells, clock gates) against RTL. Host block, bus and FIFOs: inputs recorded from the lock-step test. Pads and memory ports: random.
`timescale 1ns/1ps
module gate_tb; parameter N = 1000; integer n, bad = 0, i; reg clk = 0, rst_n = 0; reg [31:0] v [0:16*N-1];
    initial begin $readmemh("stim.hex", v); end
    wire [31:0] w [0:15]; genvar g; reg [31:0] c [0:15]; generate for (g = 0; g < 16; g = g + 1) assign w[g] = c[g]; endgenerate
    wire [274:0] qa, qb;
    `define P(o) .clk(clk), .rst_n(rst_n), .cs(w[0][0]), .sck(w[0][1]), .mosi(w[0][2]), .push(w[1][3:0]), .eat(w[2][3:0]), .din0(w[3]), .din1(w[4]), .din2(w[5]), .din3(w[6]), .dtag(w[7][19:0]), .irq(w[8][3:0]), .halted(w[9][3:0]), .paused(w[10][3:0]), .cause(w[11][11:0]), .pc(w[12][27:0]), .clash(w[13][0]), .fset(w[14][7:0]), .fclr(w[15][7:0]), \
        .miso(o[0]), .run(o[4:1]), .pause(o[8:5]), .step(o[12:9]), .on(o[16:13]), .mem_we(o[20:17]), .mem_addr(o[26:21]), .owner(o[58:27]), .bus(o[90:59]), .flags(o[98:91]), .txl(o[106:99]), .rxl(o[114:107]), .tags(o[134:115]), .tx0(o[166:135]), .tx1(o[198:167]), .tx2(o[230:199]), .tx3(o[262:231])
    host_tb a (`P(qa)); host_tb_net b (`P(qb)); assign qa[274:263] = 0, qb[274:263] = 0;
    reg [299:0] r; wire [47:0] pa, pb; wire [145:0] ma, mb; reg [7:0] ui, uio; reg [31:0] own;
    ptv_pads     pr (.clk(clk), .rst_n(rst_n), .ui_in(ui), .uio_in(uio), .uo_out(pa[7:0]), .uio_out(pa[15:8]), .uio_oe(pa[23:16]), .miso(r[0]), .owner(own), .val(r[64:1]), .od(r[128:65]), .dir(r[160:129]), .pads(pa[47:24]));
    ptv_pads_net pn (.clk(clk), .rst_n(rst_n), .ui_in(ui), .uio_in(uio), .uo_out(pb[7:0]), .uio_out(pb[15:8]), .uio_oe(pb[23:16]), .miso(r[0]), .owner(own), .val(r[64:1]), .od(r[128:65]), .dir(r[160:129]), .pads(pb[47:24]));
    ptv_mempair     mr (.clk(clk), .rst_n(rst_n), .run(own[1:0]), .halted(r[187:186]), .addr(r[13:0]), .we(r[17:14]), .wdata(r[81:18]), .rdata(ma[63:0]), .h_we(r[83:82]), .h_addr(r[89:84]), .h_data(r[121:90]), .clash(ma[64]), .s_addr(ma[76:65]), .s_we(ma[80:77]), .s_wdata(ma[144:81]), .s_rdata(r[185:122]));
    ptv_mempair_net mn (.clk(clk), .rst_n(rst_n), .run(own[1:0]), .halted(r[187:186]), .addr(r[13:0]), .we(r[17:14]), .wdata(r[81:18]), .rdata(mb[63:0]), .h_we(r[83:82]), .h_addr(r[89:84]), .h_data(r[121:90]), .clash(mb[64]), .s_addr(mb[76:65]), .s_we(mb[80:77]), .s_wdata(mb[144:81]), .s_rdata(r[185:122]));
    assign ma[145] = 0, mb[145] = 0;
    always #8 clk = ~clk;
    initial begin for (i = 0; i < 16; i = i + 1) c[i] = i == 0; r = 0; ui = 128; uio = 255; own = 0; #30 rst_n = 1;
        for (n = 0; n < N; n = n + 1) begin @(negedge clk); for (i = 0; i < 16; i = i + 1) c[i] = v[16*n + i]; for (i = 0; i < 10; i = i + 1) r[30*i +: 30] = $random; if (n % 3 == 0) begin ui = $random; uio = uio ^ ($random & $random & $random); end if (n % 200 == 0) own = $random;
            #6; if (qa !== qb | pa !== pb | ma !== mb) begin bad = bad + 1; if (bad < 4) $display("clock %0d: %h %h | %h %h", n, qa ^ qb, pa ^ pb, ma ^ mb, qb); end end
        $display("%0d clocks, %0d differences (unknown values count as differences)", N, bad); $finish; end
endmodule
