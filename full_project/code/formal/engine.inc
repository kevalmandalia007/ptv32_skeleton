    // Control invariants of the whole engine for any program, any pins and any host behaviour.
    reg up = 0; always @(posedge clk) begin up <= 1; assume (rst_n == up); end
    // the program SRAM: same address twice and nothing written = same word again
    reg [6:0] a1 = 0, a2 = 0; reg w1 = 0, w2 = 0; reg [31:0] r1 = 0; reg [1:0] seen = 0;
    always @(posedge clk) begin
        a1 <= mem_addr; a2 <= a1; w1 <= |mem_we; w2 <= w1; r1 <= mem_rdata; if (!(&seen)) seen <= seen + 1;
        if (&seen & a1 == a2 & !w1 & !w2) assume (mem_rdata == r1);
    end
    wire quiet = !do_ & mem_we == 0 & flag_set == 0 & flag_clr == 0 & !irq & !rx_push & !osr_take & !wb_en;
    wire [39:0] pin_state = {pin_val, pin_od, pin_dir}; reg [39:0] pin_was = 0; reg frozen = 0;
    always @(posedge clk) begin
        pin_was <= pin_state; frozen <= rst_n & (!run | halted | paused);
        if (rst_n & up) begin
            // ranges
            assert (osr_cnt <= 32); assert (isr_cnt <= 32); assert (tx_level <= 2); assert (rx_level <= 2);
            assert (timer_zero == (timer == 0));
            // FIFOs are never over- or underrun
            assert ({1'b0, do_ & bypass} + {1'b0, osr_take} <= tx_level); assert (!(rx_push & rx_level == 2));
            // the CRC unit is left alone while it works, and only sees masked fields
            if (crc_busy) assert (!(do_ & crc_on & (crc_in ? is_in : is_out)) & !(cfg_we & crc_spr));
            if (do_ & (is_in | is_out) & n != 0) assert ((mv >> n) == 0);
            // the word in front of the decoder is the one at pc, whenever it is used
            if (active & !second) assert (a1 == pc);
            // one activity at a time
            assert (waiting + pend + second <= 1); assert (!(ld_busy & !second & !halted & !paused & (&age) & run)); assert (!(ld_busy & do_));
            if (waiting & active) assert (is_wait & !illegal); if (pend & active) assert (is_in & !illegal);
            if (waiting | pend | second) assert (&age);
            if (halted) assert (!waiting & !pend & !second); assert (seen >= age);
            // reserved encodings do nothing but halt
            if (illegal & slot) assert (quiet & !done); if (|mem_we) assert (is_st & !illegal);
            // stopped, halted or paused: nothing moves (a LOAD that was under way may still land)
            if (!run | halted | paused) begin assert (!do_ & mem_we == 0 & flag_set == 0 & flag_clr == 0 & !irq & !rx_push & !osr_take); end
            if (frozen) assert (pin_state == pin_was);
            if (paused & (&age)) assert (!waiting & !pend);
        end
    end
