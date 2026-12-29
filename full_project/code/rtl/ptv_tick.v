// Clock divider (16.8 fixed point) and the 32-bit tick timer.
//
// "left" is the distance to the next tick in 1/256 clocks, minus one: a tick is a clock with left < 0, so tick is simply the
// sign flop. Every clock takes 1.0 off; a tick adds the period as well, which keeps the fraction. DIV holds the period minus
// 1.0, so both cases are one addition: + DIV on a tick, - 1.0 otherwise.
`default_nettype none
module ptv_tick (
    input  wire        clk, rst_n,
    input  wire        hold,            // engine not started: stay in phase with the first clock
    input  wire        rephase,         // next clock is a tick (WAIT wake-up)
    input  wire        div_we, timer_we,
    input  wire        timer_en,        // tick seen by the timer
    input  wire [31:0] wdata,
    output wire        tick,
    output wire [31:0] timer,
    output reg         timer_zero       // registered: a 32-bit compare does not fit in front of the condition mux
);
    wire [23:0] div;
    ptv_reg #(.W(24)) u_div (.clk(clk), .rst_n(rst_n), .en(div_we), .d(wdata[23:0]), .q(div));

    reg  [24:0] left;
    wire [24:0] step = tick ? {1'b0, div} : 25'h1FFFF00;
    assign tick = left[24];
    always @(posedge clk or negedge rst_n)
        if (!rst_n)                         left <= {25{1'b1}};
        else if (hold | rephase | div_we)   left <= {25{1'b1}};
        else                                left <= left + step;

    wire run_down = timer_en & !timer_zero;
    wire [31:0] timer_d  = timer_we ? wdata : timer - 32'd1;
    ptv_reg #(.W(32)) u_timer (.clk(clk), .rst_n(rst_n), .en(timer_we | run_down), .d(timer_d), .q(timer));
    always @(posedge clk or negedge rst_n)
        if (!rst_n)                    timer_zero <= 1'b1;
        else if (timer_we | run_down)  timer_zero <= timer_d == 32'd0;
endmodule
`default_nettype wire
