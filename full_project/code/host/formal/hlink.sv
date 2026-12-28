// Serial link, any behaviour of the three wires, any read data. Reference: a plain 32-bit history of the MOSI samples and the
// data that was loaded. Shows that receiving and sending in one register never disturb each other, whatever the command.
module p_hlink (input wire clk, input wire cs, sck, mosi, irq, input wire [3:0] room, rxw, input wire [31:0] rdata);
    wire f_next; reg was_word = 0; wire [0:0] f_sck_d; wire [0:0] f_hdr; wire [4:0] f_n; wire [31:0] f_sh; wire [3:0] f_cmd;
    reg rst_n = 0; always @(posedge clk) rst_n <= 1;
    wire miso, load, head, done, wr_mem, wr, sr, sf; wire [31:0] word; wire [7:0] addr;
    ptv_hlink d (.f_next(f_next), .f_sck_d(f_sck_d), .f_hdr(f_hdr), .f_n(f_n), .f_sh(f_sh), .f_cmd(f_cmd), .clk(clk), .rst_n(rst_n), .cs(cs), .sck(sck), .mosi(mosi), .miso(miso), .irq(irq), .tx_room(room), .rx_word(rxw), .rdata(rdata), .load(load), .head(head), .done(done), .wr_mem(wr_mem), .word(word), .wr(wr), .sp_reg(sr), .sp_fifo(sf), .addr(addr));
    reg [31:0] hist = 0, sent = 0; reg reading = 0, was_done = 0, was_wr = 0; reg [7:0] was_addr = 0; reg fresh = 0;
    wire rise = sck & !f_sck_d & !cs; integer i;
    wire [4:0] n = f_n;
    always @(posedge clk) if (rst_n) begin
        if (rise) hist <= {hist[30:0], mosi};
        if (cs) reading <= 0; else if (rise & (n == 0 | (f_hdr & n == 8))) begin reading <= load | f_hdr; sent <= rdata; end
        was_done <= done; was_word <= done & !f_hdr; was_wr <= wr & f_cmd[1:0] == 2; was_addr <= addr; fresh <= rise & n == 31;
        // ---- a finished word is what came in on MOSI, for writes, reads and both together
        for (i = 0; i < 32; i = i + 1) if ((f_hdr ? i + 8 < n : (i < n)) | (done & i < (f_hdr ? 24 : 32))) assert (word[i] == hist[i]);
        // ---- MISO: bit 32-n of the loaded data after the n-th edge
        if (reading & !cs & !f_hdr & n != 0) assert (miso == sent[5'd0 - n]);
        if (reading & !cs & f_hdr & n > 8) assert (miso == sent[6'd40 - n]);
        for (i = 0; i < 32; i = i + 1) if (reading & !f_hdr & n != 0 & i + n <= 32) assert (f_sh[i + n - 1] == sent[i]);
        for (i = 0; i < 32; i = i + 1) if (reading & f_hdr & n > 8 & i + n <= 40) assert (f_sh[i + n - 9] == sent[i]);
        if (cs) assert (miso == irq);
        // ---- framing
        assert (done == fresh); if (done) assert (f_sck_d & n == 0); if (was_done) assert (!done); assert (f_next == was_word); if (was_word) assert (was_done);
        if (f_hdr) assert (n >= 8 | done);
        if (load) assert (f_cmd[2] & !f_hdr); if (wr) assert (f_cmd[3] & !f_hdr);
        assert (wr_mem == was_wr); if (wr_mem) assert (addr == was_addr);       // the address is still that of the word
    end else begin reading <= 0; was_done <= 0; was_word <= 0; was_wr <= 0; fresh <= 0; end
endmodule
