// Four engines with the real link, flags, pad selection and input synchronisers, each with a behavioural 128-word memory. Driven from quad.cpp.
module quad_tb (
    input  wire clk, rst_n, input wire [3:0] run, tx_we, host_pop, input wire [31:0] tx0, tx1, tx2, tx3, input wire [23:0] pads, input wire [47:0] timebase, owner,
    input  wire [23:0] owned,
    output reg  [23:0] out, oe, output wire [3:0] irq, halted, output wire [11:0] cause
);
    wire [31:0] rx [0:3], htx [0:3]; wire [1:0] txl [0:3], rxl [0:3]; wire [19:0] tags; wire [3:0] room, dst; wire [1:0] src; wire go; wire [15:0] val [0:3], od [0:3]; wire [7:0] dir [0:3], fs [0:3], fc [0:3];
    assign htx[0] = tx0, htx[1] = tx1, htx[2] = tx2, htx[3] = tx3;
    reg [31:0] bus; reg [3:0] bus_to; reg [7:0] flags; reg [23:0] s1, s2;
    ptv_link link (.clk(clk), .rst_n(rst_n), .tags(tags), .room(room), .hold(|tx_we), .src(src), .go(go), .dst(dst));
    always @(posedge clk or negedge rst_n) if (!rst_n) begin bus_to <= 0; flags <= 0; end else begin
        bus <= rx[src]; bus_to <= dst; flags <= (flags & ~(fc[0] | fc[1] | fc[2] | fc[3])) | fs[0] | fs[1] | fs[2] | fs[3]; end
    always @(posedge clk) begin s1 <= pads; s2 <= s1; end
    genvar k, p;
    generate for (k = 0; k < 4; k = k + 1) begin : e
        wire [6:0] a; wire [1:0] we; wire [31:0] wd; reg [31:0] rd; reg [31:0] mem [0:127] /*verilator public_flat_rw*/;
        always @(posedge clk) begin if (we == 0) rd <= mem[a]; else rd <= 32'hDEADBEEF; if (we[0]) mem[a][15:0] <= wd[15:0]; if (we[1]) mem[a][31:16] <= wd[31:16]; end
        assign room[k] = {1'b0, txl[k]} + {2'b0, bus_to[k]} < 3'd2;
        ptv_engine dut (.clk(clk), .rst_n(rst_n), .run(run[k]), .pause(1'b0), .step(1'b0), .paused(), .mem_addr(a), .mem_we(we), .mem_wdata(wd), .mem_rdata(rd), .pads(s2), .pin_val(val[k]), .pin_od(od[k]), .pin_dir(dir[k]),
            .tx_we(tx_we[k] | bus_to[k]), .tx_data(bus_to[k] ? bus : htx[k]), .tx_level(txl[k]), .rx_data(rx[k]), .rx_tag(tags[5*k +: 5]), .rx_served(go && src == k ? dst : 4'd0), .rx_host_pop(host_pop[k]), .rx_level(rxl[k]),
            .flags(flags), .flag_set(fs[k]), .flag_clr(fc[k]), .timebase(timebase), .irq(irq[k]), .irq_cause(cause[3*k +: 3]), .halted(halted[k]), .pc());
    end
    // pads: the engine's pin latch is the output flop, behind it only the static owner and open-drain selection
    for (p = 0; p < 24; p = p + 1) begin : pad
        localparam integer Q = p == 23 ? 15 : p - 5; wire [1:0] o = owner[2*p +: 2];
        if ((p >= 5 && p <= 19) || p == 23) always @* begin
            out[p] = val[o][Q] & !od[o][Q]; oe[p] = owned[p] & (od[o][Q] ? !val[o][Q] : p <= 12 ? dir[o][(p-5) & 7] : 1'b1); end
        else always @* begin out[p] = 0; oe[p] = 0; end
    end endgenerate
endmodule
