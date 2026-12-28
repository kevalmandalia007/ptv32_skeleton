// Pin block: one clock from an arbitrary state, checked pin by pin against "pin (base + i) mod 24".
`default_nettype none
module p_pins (input wire clk, input wire [23:0] pads, input wire [4:0] ib, ob, sb, xb, oc, sc, input wire [9:0] roles, input wire [7:0] turn, input wire se, input wire [4:0] side,
               input wire we_val, we_dir, we_od, ss, so, input wire [4:0] n, input wire [15:0] wd, input wire blind, input wire [14:0] ca, cb, input wire [4:0] pin, input wire [3:0] idx);
    wire [15:0] in_win, was, pin_val, pin_od; wire [7:0] pin_dir; wire ha, hb;
    ptv_pins u (.clk(clk), .rst_n(1'b1), .pads(pads), .in_base(ib), .out_base(ob), .set_base(sb), .side_base(xb), .out_count(oc), .set_count(sc), .side_roles(roles), .turn(turn), .side_en(se),
        .side(side), .we_val(we_val), .we_dir(we_dir), .we_od(we_od), .sel_set(ss), .sel_out(so), .n(n), .wdata(wd), .no_history(blind), .eva_cfg(ca), .evb_cfg(cb),
        .in_win(in_win), .was(was), .hit_a(ha), .hit_b(hb), .pin_val(pin_val), .pin_od(pin_od), .pin_dir(pin_dir));
    // values and directions as 24-entry maps
    wire [23:0] V = {pin_val[15], 3'd0, pin_val[14:0], 5'd0}, O = {pin_od[15], 3'd0, pin_od[14:0], 5'd0}, D = {11'd0, pin_dir, 5'd0};
    wire drivable = (pin >= 5 && pin <= 19) || pin == 23, bidir = pin >= 5 && pin <= 12;
    wire [4:0] base = ss ? sb : ob;
    wire [5:0] want = so ? (n == 0 ? 6'd32 : n) : ss ? sc : oc, cnt = want > 16 ? 6'd16 : want;
    wire [5:0] off  = pin >= base ? pin - base : pin + 24 - base;           // index of the pin in the written window
    wire [5:0] sidx = pin >= xb ? pin - xb : pin + 24 - xb;                 // and among the side-set controls
    wire in_w = off < cnt;
    wire [1:0] role = sidx < 5 ? roles[2 * sidx[2:0] +: 2] : 2'd3;
    wire [4:0] r2 = {roles[9:8] == 2, roles[7:6] == 2, roles[5:4] == 2, roles[3:2] == 2, roles[1:0] == 2};
    wire [2:0] pd = pin - 5;
    reg ev, eo, ed;                                                         // expected next value of this pin
    always @* begin
        ev = we_val && in_w ? wd[off[3:0]] : se && role == 0 ? side[sidx[2:0]] : V[pin];
        eo = we_od && in_w ? wd[off[3:0]] : O[pin];
        ed = we_dir && in_w ? wd[off[3:0]] : se && role == 1 ? side[sidx[2:0]] : se && r2 != 0 && turn[pd] ? |(r2 & side) : D[pin];
    end
    function event_(input [14:0] c, input [15:0] now, old);
        reg a, b; begin
            a = now[c[5:2]]; b = old[c[5:2]];
            event_ = c[1:0] == 2 ? now != old && !blind :
                     c[1:0] == 1 ? (c[7:6] == 0 ? !b && a && !blind : c[7:6] == 1 ? b && !a && !blind : c[7:6] == 2 ? a != b && !blind : a == c[8]) && (!c[13] || now[c[12:9]] == c[14]) : 0;
        end
    endfunction
    reg started = 0; reg pv, po, pdr, pin_ok, pb; reg [4:0] pp; reg [15:0] lastwin;
    wire [5:0] rd = ib + idx;
    always @(posedge clk) begin
        assume (ib < 24 && ob < 24 && sb < 24 && xb < 24 && pin < 24);
        started <= 1; pv <= ev; po <= eo; pdr <= ed; pp <= pin; pin_ok <= drivable; pb <= bidir; lastwin <= in_win;
        assert (in_win[idx] == pads[rd >= 24 ? rd - 24 : rd]);
        assert (ha == event_(ca, in_win, was)); assert (hb == event_(cb, in_win, was));
        if (started) begin
            if (pin_ok) begin assert (V[pp] == pv); assert (O[pp] == po); end
            if (pb) assert (D[pp] == pdr);
            assert (was == lastwin);
        end
    end
endmodule
