    // TX FIFO against a queue of two words, q0 the older one
    reg up = 0; always @(posedge clk) begin up <= 1; assume (rst_n == up); end
    reg [31:0] q0, q1; reg [1:0] cnt = 0;
    wire [1:0] pops = pop_head + pop_refill, kept = cnt - pops;
    wire [31:0] k0 = pops == 0 ? q0 : q1;
    integer k; reg [31:0] in; always @* for (k = 0; k < 32; k = k + 1) in[k] = reverse ? din[31-k] : din[k];
    always @(posedge clk) begin
        assume (pops <= cnt);                                   // the engine never takes more than there is: proven in engine.inc
        if (!rst_n) cnt <= 0;
        else begin
            cnt <= kept + (we && cnt < 2); q0 <= kept == 0 ? in : k0; q1 <= kept == 1 ? in : q1;
            if (up) begin
                assert (level == cnt); assert (cnt <= 2);
                if (cnt >= 1) assert (head == q0);
                if (cnt == 2) assert (refill == (pop_head ? q1 : q0));
                if (cnt == 1 && !pop_head) assert (refill == q0);
                if (cnt == 2) assert ((rp ? m0 : m1) == q1);
            end
        end
    end
