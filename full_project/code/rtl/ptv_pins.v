// Pin side of an engine: the IN window with its edge history, the two event detectors, and the latches behind the pads.
// All windows are a base plus an index, modulo 24 (P23 is followed by P0).
//
// Only pads that can be driven have latches: 16 values (P5-P19, P23) and 8 directions (P5-P12, the uio pads).
`default_nettype none
module ptv_pins (
    input  wire        clk, rst_n,
    input  wire [23:0] pads,                    // synchronised levels
    input  wire [4:0]  in_base, out_base, set_base, side_base, out_count, set_count,
    input  wire [9:0]  side_roles,              // per control: 0 value, 1 direction, 2 direction of the turn group, 3 unused
    input  wire [7:0]  turn,                    // P12..P5: pins turned round by role 2
    input  wire        side_en,
    input  wire [4:0]  side,
    input  wire        we_val, we_dir, we_od,   // window write
    input  wire        sel_set, sel_out,        // SET window; bit count from the instruction (OUT)
    input  wire [4:0]  n,
    input  wire [15:0] wdata,
    input  wire        no_history,              // the IN window has just moved
    input  wire [14:0] eva_cfg, evb_cfg,
    output wire [15:0] in_win, was,             // IN window now and one clock ago
    output wire        hit_a, hit_b,
    output wire [15:0] pin_val, pin_od,         // {P23, P19..P5}
    output wire [7:0]  pin_dir                  // P12..P5
);
    // rotate left by k (0..23) in a ring of 24
    function [23:0] rot24(input [23:0] v, input [4:0] k);
        reg [23:0] t;
        begin
            t = k[0] ? {v[22:0], v[23]}    : v;
            t = k[1] ? {t[21:0], t[23:22]} : t;
            t = k[2] ? {t[19:0], t[23:20]} : t;
            t = k[3] ? {t[15:0], t[23:16]} : t;
            rot24 = k[4] ? {t[7:0], t[23:8]} : t;
        end
    endfunction
    // and to the right
    function [23:0] ror24(input [23:0] v, input [4:0] k);
        reg [23:0] t;
        begin
            t = k[4] ? {v[15:0], v[23:16]} : v;
            t = k[3] ? {t[7:0], t[23:8]}   : t;
            t = k[2] ? {t[3:0], t[23:4]}   : t;
            t = k[1] ? {t[1:0], t[23:2]}   : t;
            ror24 = k[0] ? {t[0], t[23:1]} : t;
        end
    endfunction

    // ---- inputs
    reg  [15:0] prev;
    wire [23:0] in_ring = ror24(pads, in_base);
    assign in_win = in_ring[15:0];
    always @(posedge clk or negedge rst_n)
        if (!rst_n) prev <= 16'd0;
        else        prev <= in_win;
    assign was = prev;

    // event: [1:0] source (1 pin relation, 2 any change), [5:2] pin A, [7:6] rise / fall / either / level, [8] level,
    //        [12:9] pin B, [13] B must match, [14] B level
    function hit(input [14:0] c, input [15:0] now, old, input changed, blind);
        reg a, b;
        begin
            a = now[c[5:2]];
            b = old[c[5:2]];
            case (c[7:6])
                2'd0: a = a & !b & !blind;
                2'd1: a = !a & b & !blind;
                2'd2: a = (a ^ b) & !blind;
                2'd3: a = a == c[8];
            endcase
            hit = c[1] ? !c[0] & changed & !blind : c[0] & a & (!c[13] | now[c[12:9]] == c[14]);
        end
    endfunction
    wire changed = in_win != prev;
    assign hit_a = hit(eva_cfg, in_win, prev, changed, no_history);
    assign hit_b = hit(evb_cfg, in_win, prev, changed, no_history);

    // ---- window write: data turned to the base; the pins written run from first to last = first + count - 1 around the ring
    function [23:0] ring(input [4:0] first, input [4:0] count);     // first 0..23, count 0..16
        reg [5:0] over;
        reg [4:0] stop;
        integer k;
        begin
            over = {1'b0, first} + {1'b0, count} - 6'd24;
            stop = over[5] ? first + count : over[4:0];             // one behind the last pin
            for (k = 0; k < 24; k = k + 1)
                ring[k] = over[5] ? k[4:0] >= first & k[4:0] < stop : k[4:0] >= first | k[4:0] < stop;
        end
    endfunction
    function [4:0] upto16(input [4:0] c); upto16 = {c[4], c[3:0] & {4{!c[4]}}}; endfunction
    wire [4:0]  cnt  = upto16(sel_out ? {n[4] | n == 5'd0, n[3:0]} : sel_set ? set_count : out_count);
    wire [4:0]  base = sel_set ? set_base : out_base;
    wire [23:0] w_d  = rot24({8'd0, wdata}, base);
    wire [23:0] w_m  = ring(base, cnt);

    // ---- side-set: control i drives pin side_base + i
    reg  [4:0]  as_val, as_dir, as_win;
    integer i;
    always @* for (i = 0; i < 5; i = i + 1) begin
        as_val[i] = side_roles[2*i +: 2] == 2'd0;
        as_dir[i] = side_roles[2*i +: 2] == 2'd1;
        as_win[i] = side_roles[2*i +: 2] == 2'd2;
    end
    wire [23:0] at = rot24(24'd1, side_base);           // one-hot: pin of control 0
    wire        win_en  = side_en & |as_win;
    wire        win_dir = |(as_win & side);

    genvar q;
    generate
        for (q = 0; q < 16; q = q + 1) begin : pad
            localparam integer P = q == 15 ? 23 : q + 5;
            wire [4:0] here = {at[(P + 20) % 24], at[(P + 21) % 24], at[(P + 22) % 24], at[(P + 23) % 24], at[P]};   // control i sits on this pin
            wire side_d = |(here & side);
            wire side_v = side_en & |(here & as_val);
            // OUT / MOV / SET beat a side-set to the same pin in the same clock
            wire hit_v  = we_val & w_m[P];
            ptv_reg #(.W(1)) u_val (.clk(clk), .rst_n(rst_n), .en(hit_v | side_v), .d(hit_v ? w_d[P] : side_d), .q(pin_val[q]));
            ptv_reg #(.W(1)) u_od  (.clk(clk), .rst_n(rst_n), .en(we_od & w_m[P]), .d(w_d[P]), .q(pin_od[q]));
            if (q < 8) begin : dir
                wire side_1 = side_en & |(here & as_dir);
                wire side_2 = win_en & turn[q];
                wire hit_w  = we_dir & w_m[P];
                ptv_reg #(.W(1)) u_dir (.clk(clk), .rst_n(rst_n), .en(hit_w | side_1 | side_2),
                    .d(hit_w ? w_d[P] : side_1 ? side_d : win_dir), .q(pin_dir[q]));
            end
        end
    endgenerate
    wire _unused = &{1'b0, in_ring[23:16]};
endmodule
`default_nettype wire
