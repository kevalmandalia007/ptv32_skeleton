// Serial side of the host link: CMD (8) | ADDR (16) | 32-bit words, MSB first (host/register-map.md).
//
// One shift register does both directions. In a word that reads, its first rising SCK edge loads the read data instead of
// shifting; the MOSI bit of that edge is safe in "m", which sits in front of the register. So a word can be sent and received
// in the same 32 clocks, and a word that does not read returns the previous one (echo).
// The first edge of the header loads STATUS, so every transaction starts by showing the host the state of all engines.
// The bit counter starts at 8 behind the header's 24 bits, so header and words end at the same count.
`default_nettype none
module ptv_hlink (
    input  wire        clk, rst_n,
    input  wire        cs, sck, mosi,       // behind the two synchroniser flops
    output wire        miso,                // to the pad: IRQ | READY | data
    input  wire        irq,                 // from a flop
    input  wire [3:0]  tx_room, rx_word,    // per engine: TX FIFO takes a word / a word for the host is at the RX head
    input  wire [31:0] rdata,               // read data for the word that starts in this clock
    output wire        load,                // rdata is taken in this clock, for a word that reads
    output wire        head,                // the header is coming in: rdata must be STATUS
    output reg         done,                // a word is complete in "word"
    output wire        wr_mem,              // clock after "done": write the bus register to program memory
    output wire [31:0] word,
    output wire        wr, sp_reg, sp_fifo, // command of the running transaction
    output reg  [7:0]  addr                 // [7:6] engine, [5:0] memory word, [1:0] register
);
    reg        sck_d, m, hdr;
    reg  [4:0] n;
    wire [31:0] sh;
    wire [3:0] cmd;                         // [1:0] space, [2] read, [3] write
    reg        next;                        // clock after a word: it is on the bus now; step the address
    wire rise  = sck & !sck_d & !cs;
    wire start = n == 5'd0 & !hdr;          // between two words
    assign sp_reg  = cmd[1:0] == 2'd0;
    assign sp_fifo = cmd[1:0] == 2'd1;
    assign wr   = cmd[3] & done & !hdr;
    assign wr_mem = cmd[3] & next & cmd[1:0] == 2'd2;
    assign load = rise & start & cmd[2];
    assign head = hdr;
    assign word = {sh[30:0], m};
    wire   fill = load | (hdr & n == 5'd8);
    ptv_reg #(.W(32)) u_sh  (.clk(clk), .rst_n(rst_n), .en(rise), .d(fill ? rdata : word), .q(sh));
    ptv_reg #(.W(4))  u_cmd (.clk(clk), .rst_n(rst_n), .en(done & hdr), .d(word[19:16]), .q(cmd));

    wire [1:0] e = addr[7:6];
    wire ready = !sp_fifo | ((!cmd[3] | tx_room[e]) & (!cmd[2] | rx_word[e]));
    assign miso = cs ? irq : (start & !sck) ? ready : sh[31];

    wire [5:0] low = addr[5:0] + 6'd1;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            sck_d <= 1'b0; m <= 1'b0; hdr <= 1'b1; n <= 5'd8; done <= 1'b0; next <= 1'b0; addr <= 8'd0;
        end else begin
            sck_d  <= sck;
            if (rise) m <= mosi;
            n      <= cs ? 5'd8 : n + {4'd0, rise};
            done   <= rise & (&n);
            hdr    <= cs | (hdr & !done);
            next   <= done & !hdr;
            // in FIFO space the address stays on its engine
            if (done & hdr) addr <= word[7:0];
            else if (next)  addr <= {addr[7:6] + {1'b0, (&addr[5:0]) & !sp_fifo}, low};
        end
endmodule
`default_nettype wire
