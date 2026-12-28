// Host block: serial link, registers, flags and interrupt line. Register map: host/register-map.md.
// Few bits are stored on purpose: a flop costs 5 gates. CTRL and OWNER are write-only, STATUS clears its interrupt bits when read.
`default_nettype none
module ptv_host (
    input  wire        clk, rst_n,
    input  wire        cs, sck, mosi,       // synchronised
    output wire        miso,
    // bus
    output wire        h_word, h_push, h_pop,
    output wire [1:0]  h_eng,
    output wire [31:0] h_data,
    input  wire [31:0] rx_sel,
    input  wire [3:0]  room,
    input  wire        overrun,
    // program memory: word on the bus, one clock behind h_word
    output wire [3:0]  mem_we,
    output wire [5:0]  mem_addr,
    input  wire        mem_clash,
    // engines
    output wire [3:0]  run, pause, step, on,
    input  wire [3:0]  irq, halted, paused, rx_word,    // rx_word: tag bit 4 of the RX head
    input  wire [11:0] irq_cause,
    input  wire [27:0] pc,
    input  wire [7:0]  tx_level,
    // chip-wide
    output wire [31:0] owner,               // [2i+1:2i] engine that drives pad P(5+i), [30] filter P5-P8, [31] filter P9-P12
    input  wire [7:0]  flag_set, flag_clr,  // of all engines together
    output reg  [7:0]  flags
);
    localparam [15:0] CHIP_ID = 16'h3213;   // PTV-32, ISA 1.3
    wire        load, head, wr, sp_reg, sp_fifo, wr_mem;
    wire [7:0]  addr;
    wire [31:0] rdata;
    reg         irq_line;
    ptv_hlink u_link (.clk(clk), .rst_n(rst_n), .cs(cs), .sck(sck), .mosi(mosi), .miso(miso), .irq(irq_line), .tx_room(room), .rx_word(rx_word),
        .rdata(rdata), .load(load), .head(head), .done(h_word), .wr_mem(wr_mem), .word(h_data), .wr(wr), .sp_reg(sp_reg), .sp_fifo(sp_fifo), .addr(addr));
    assign h_eng    = addr[7:6];
    assign h_push   = wr & sp_fifo;
    assign h_pop    = load & sp_fifo;
    assign mem_addr = addr[5:0];
    assign mem_we   = {3'd0, wr_mem} << addr[7:6];

    // ------------------------------------------------------------ write
    wire [3:0] sel = 4'd1 << addr[1:0];
    wire       wreg = wr & sp_reg;
    wire [3:0] en_rx, en_tx;
    ptv_reg #(.W(20)) u_ctrl  (.clk(clk), .rst_n(rst_n), .en(wreg & sel[0]), .d({h_data[23:16], h_data[11:0]}), .q({en_tx, en_rx, on, pause, run}));
    ptv_reg #(.W(32)) u_owner (.clk(clk), .rst_n(rst_n), .en(wreg & sel[1]), .d(h_data), .q(owner));
    assign step = h_data[15:12] & {4{wreg & sel[0]}};
    wire [15:0] fw = h_data[15:0] & {16{wreg & sel[2]}};

    // ------------------------------------------------------------ read
    reg  [3:0]  pend;
    reg  [11:0] cause;
    reg         err_tx, err_mem;
    wire [31:0] pcs;
    // the top 24 bits also come back with every header: all that is needed to choose the next step
    wire [31:0] status = {rx_word, tx_level, pend, halted, cause};
    wire [31:0] info = {CHIP_ID, 6'd0, err_mem, err_tx, flags};
    genvar k;
    generate for (k = 0; k < 4; k = k + 1) begin : e
        assign pcs[8*k +: 8]    = {paused[k], pc[7*k +: 7]};
        always @(posedge clk or negedge rst_n)
            if (!rst_n)      cause[3*k +: 3] <= 3'd0;
            else if (irq[k]) cause[3*k +: 3] <= irq_cause[3*k +: 3];
    end endgenerate
    wire word_reg = sp_reg & !head;
    assign rdata = (rx_sel & {32{sp_fifo & !head}}) | (status & {32{(sp_reg & sel[0]) | head}}) | (pcs & {32{word_reg & sel[1]}}) | (info & {32{word_reg & sel[2]}});
    wire rreg = load & sp_reg;

    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin pend <= 4'd0; err_tx <= 1'b0; err_mem <= 1'b0; flags <= 8'd0; irq_line <= 1'b0; end
        else begin
            pend     <= irq | (pend & {4{!(rreg & sel[0])}});           // set beats clear, for all of these
            err_tx   <= overrun   | (err_tx  & !(rreg & sel[2]));
            err_mem  <= mem_clash | (err_mem & !(rreg & sel[2]));
            flags    <= flag_set | fw[7:0] | (flags & ~(flag_clr | fw[15:8]));
            irq_line <= |{pend, halted, err_tx, err_mem, rx_word & en_rx, room & en_tx};
        end
endmodule
`default_nettype wire
