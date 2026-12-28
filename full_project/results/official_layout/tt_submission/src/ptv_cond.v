// Condition unit of JMP and WAIT. Every input comes from a flop, so the only late signal is the 6-bit select.
`default_nettype none
module ptv_cond (
    input  wire        inv,
    input  wire [5:0]  code,
    input  wire [31:0] x, y, z, w,
    input  wire        osr_bit, isr_bit, osr_empty, isr_full, tx_ne, rx_full, timer_zero, ev_a, ev_b,
    input  wire [15:0] pin, was,
    input  wire        blind,           // no edge history in this clock
    input  wire [7:0]  flags,
    input  wire [2:0]  flagxor,
    output wire        hit
);
    wire [3:0] nz  = {|w, |z, |y, |x};
    wire [3:0] neg = {w[31], z[31], y[31], x[31]};
    wire [2:0] fn  = code[2:0] ^ flagxor;
    wire       now = pin[code[3:0]], prior = was[code[3:0]];
    reg misc, v;
    always @* case (code[2:0])
        3'd0: misc = timer_zero;
        3'd1: misc = x == y;
        3'd2: misc = osr_empty;
        3'd3: misc = isr_full;
        3'd4: misc = tx_ne;
        3'd5: misc = rx_full;
        3'd6: misc = ev_a;
        3'd7: misc = ev_b;
    endcase
    always @* casez (code)
        6'b0000??: v = code[1] ? isr_bit : code[0] ? osr_bit : 1'b1;
        6'b0001??: v = !nz[code[1:0]];
        6'b0010??: v = nz[code[1:0]];                               // REG--: tested before the decrement
        6'b0011??: v = neg[code[1:0]];
        6'b01????: v = now;
        6'b10????: v = inv ^ (now != inv & prior == inv & !blind);     // INV picks the falling edge
        6'b110???: v = flags[fn];
        6'b111???: v = misc;
    endcase
    assign hit = v ^ inv;
endmodule
`default_nettype wire
