    // RX FIFO against a queue of two tagged words; every destination takes a word once and it leaves behind the last one
    reg up = 0; always @(posedge clk) begin up <= 1; assume (rst_n == up); assume (!(push && level[1])); end
    reg [36:0] q0, q1; reg [1:0] cnt = 0;
    wire [4:0] rest = q0[36:32] & ~{host_pop, served};
    wire gone = cnt != 0 && rest == 0; wire [1:0] kept = cnt - gone; wire [36:0] in = {dtag, din};
    always @(posedge clk)
        if (!rst_n) cnt <= 0;
        else begin
            cnt <= kept + push; q0 <= kept == 0 ? in : gone ? q1 : {rest, q0[31:0]}; q1 <= kept == 1 ? in : q1;
            if (up) begin
                assert (level == cnt); assert (cnt <= 2); assert (tag == (cnt != 0 ? q0[36:32] : 5'd0));
                if (cnt != 0) assert (q == q0[31:0]);
                if (cnt == 2) assert ({rp ? t0 : t1, rp ? m0 : m1} == q1);
            end
        end
