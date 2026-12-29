// Combinational proofs: each block against a description written straight from the ISA tables, for every input value.
// Run by run.py; a top is proven when "ok" can never be 0.
`default_nettype none

// ---- adder
module p_add (input wire [31:0] a, b, input wire ci, output wire ok);
    wire [31:0] s, n, x;
    ptv_add32 u (.a(a), .b(b), .ci(ci), .sum(s), .and_(n), .xor_(x));
    assign ok = s == a + b + ci && n == (a & b) && x == (a ^ b);
endmodule

// ---- reserved encodings, spec section 3 and 5, written as "what is allowed"
module p_illegal (input wire [31:0] i, output wire ok);
    wire bad;
    ptv_decode u (.ins(i), .illegal(bad), .is_jmp(), .is_wait(), .is_in(), .is_out(), .is_push(), .is_pull(), .is_mov(), .is_set(), .is_alu(), .is_flag(), .is_ldst(),
        .is_cfg_rd(), .is_cfg_wr(), .s_sel(), .a_sel(), .imm(), .invert(), .n(), .t_alu(), .t_cfg(), .t_dec(), .t_field(), .t_in());
    reg good, rd, wr;
    wire [4:0] spr = i[14:10];
    always @* begin
        rd = spr == 1 || spr == 2 || spr == 3 || spr == 13 || spr == 15;
        wr = spr == 0 || spr == 1 || (spr >= 4 && spr <= 7) || (spr >= 10 && spr <= 15) || spr == 19;
        case (i[31:28])
            0:  good = i[16:11] != 3 && i[2:0] == 0;
            1:  good = i[16:11] != 3 && !(i[16:11] >= 8 && i[16:11] <= 11) && !i[0];
            2:  good = i[9:0] == 0;
            3:  good = i[17:14] <= 9 && i[8:0] == 0;
            4:  good = i[9:0] == 0 && (!i[17] || i[14:10] == 0);
            5:  good = i[11:10] != 3 && i[9:0] == 0;
            6:  good = i[17:15] != 7;
            7:  good = i[13:11] != 7 && (i[10] || i[9:0] <= 3);
            8:  good = i[17:16] != 3 && i[12:0] == 0;
            9:  good = i[5:4] != 3 && i[3:0] == 0;
            10: good = i[9:0] == 0 && (i[17] ? rd : wr);
            default: good = 0;
        endcase
        if (!i[27] && i[26:22] != 0) good = 0;
    end
    assign ok = bad == !good;
endmodule

// ---- decoder + datapath: every instruction that moves or computes a word
module p_datapath (input wire [31:0] i, x, y, z, w, osr, isr, cfg, mem, input wire [15:0] pins, input wire pend_i, input wire ld, input wire [1:0] ld_size, output wire ok);
    wire pend = pend_i & i[31:28] == 2;                       // only behind an IN: proven in engine.inc
    wire is_jmp, is_wait, is_in, is_out, is_push, is_pull, is_mov, is_set, is_alu, is_flag, is_ldst, is_rd, is_wr, bad, inv, t_alu, t_cfg, t_dec, t_field, t_in;
    wire [2:0] s_sel; wire [1:0] a_sel; wire [14:0] imm; wire [4:0] n; wire [31:0] src, mv, shr, isr_in, result; wire [6:0] addr;
    ptv_decode d (.ins(i), .is_jmp(is_jmp), .is_wait(is_wait), .is_in(is_in), .is_out(is_out), .is_push(is_push), .is_pull(is_pull), .is_mov(is_mov), .is_set(is_set),
        .is_alu(is_alu), .is_flag(is_flag), .is_ldst(is_ldst), .is_cfg_rd(is_rd), .is_cfg_wr(is_wr), .illegal(bad), .s_sel(s_sel), .a_sel(a_sel), .imm(imm), .invert(inv), .n(n),
        .t_alu(t_alu), .t_cfg(t_cfg), .t_dec(t_dec), .t_field(t_field), .t_in(t_in));
    ptv_datapath u (.t_alu(t_alu), .t_cfg(t_cfg), .t_dec(t_dec), .t_field(t_field), .t_in(t_in), .give_isr(is_push | pend), .ld_busy(ld), .ld_size(ld_size), .mem_rdata(ld ? mem : i),
        .s_sel(s_sel), .a_sel(a_sel), .invert(inv), .imm(imm), .alu_op(i[13:11]), .mov_rev(is_mov & i[11]), .base_sel(i[14:13]), .offset(i[12:6]), .n(n),
        .x(x), .y(y), .z(z), .w(w), .isr(isr), .osr(osr), .pins(pins), .cfg_rdata(cfg), .src(src), .mv(mv), .shr(shr), .isr_in(isr_in), .addr(addr), .result(result));
    function [31:0] r(input [1:0] k); r = k == 0 ? x : k == 1 ? y : k == 2 ? z : w; endfunction
    function [31:0] source(input [2:0] k);
        case (k) 0: source = {16'd0, pins}; 1: source = x; 2: source = y; 3: source = z; 4: source = w; 5: source = 0; 6: source = isr; 7: source = osr; endcase
    endfunction
    function [31:0] low(input [31:0] v, input [5:0] c); low = c >= 32 ? v : v & ((32'd1 << c) - 1); endfunction
    function [31:0] rev(input [31:0] v); integer k; for (k = 0; k < 32; k = k + 1) rev[k] = v[31-k]; endfunction
    wire [5:0]  nin = i[14:10] == 0 ? 32 : i[14:10], nout = i[13:9] == 0 ? 32 : i[13:9];
    wire [31:0] A = r(i[15:14]), B = i[10] ? {22'd0, i[9:0]} : r(i[1:0]);
    wire [6:0]  sum7 = r(i[14:13]) + i[12:6];
    reg good;
    always @* begin
        good = 1;
        if (ld) good = result == (ld_size == 0 ? mem : ld_size == 1 ? {16'd0, mem[15:0]} : {16'd0, mem[31:16]});
        else if (!bad) case (i[31:28])
            0: if (i[16:13] == 4'b0010) good = result == r(i[12:11]) - 1;
            2: good = isr_in == (pend ? isr : ((nin == 32 ? 0 : isr << nin) | low(source(i[17:15]), nin))) && (pend || mv == low(source(i[17:15]), nin));
            3: good = mv == low(osr, nout) && result == mv && shr == (nout == 32 ? 0 : osr >> nout);
            4: good = i[17] ? mv == x : isr_in == isr;
            5: good = mv == (i[11:10] == 0 ? source(i[14:12]) : i[11:10] == 1 ? ~source(i[14:12]) : rev(source(i[14:12]))) && result == mv;
            6: good = mv == {17'd0, i[14:0]} && result == mv;
            7: case (i[13:11])
                0: good = result == A + B;
                1: good = result == A - B;
                2: good = result == (A & B);
                3: good = result == (A | B);
                4: good = result == (A ^ B);
                5: good = result == A << B[4:0];
                6: good = result == A >> B[4:0];
            endcase
            9: good = addr == sum7 && src == r(i[16:15]);
            10: good = i[17] ? result == cfg : mv == r(i[16:15]);
        endcase
    end
    assign ok = good;
endmodule

// ---- the 64 conditions
module p_cond (input wire inv, input wire [5:0] c, input wire [31:0] x, y, z, w, input wire ob, ib, oe, isf, tn, rf, tz, ea, eb, blind, input wire [15:0] pin, was,
               input wire [7:0] flags, input wire [2:0] fx, output wire ok);
    wire hit;
    ptv_cond u (.inv(inv), .code(c), .x(x), .y(y), .z(z), .w(w), .osr_bit(ob), .isr_bit(ib), .osr_empty(oe), .isr_full(isf), .tx_ne(tn), .rx_full(rf), .timer_zero(tz), .ev_a(ea), .ev_b(eb),
        .pin(pin), .was(was), .blind(blind), .flags(flags), .flagxor(fx), .hit(hit));
    function [31:0] r(input [1:0] k); r = k == 0 ? x : k == 1 ? y : k == 2 ? z : w; endfunction
    reg v;
    always @* begin
        if (c == 0) v = 1; else if (c == 1) v = ob; else if (c == 2) v = ib; else if (c == 3) v = hit ^ inv;       // 3 is reserved
        else if (c < 8)  v = r(c - 4) == 0;
        else if (c < 12) v = r(c - 8) != 0;
        else if (c < 16) v = $signed(r(c - 12)) < 0;
        else if (c < 32) v = pin[c - 16];
        else if (c < 48) v = !blind && pin[c - 32] != was[c - 32] && pin[c - 32] != inv;
        else if (c < 56) v = flags[(c - 48) ^ fx];
        else case (c) 56: v = tz; 57: v = x == y; 58: v = oe; 59: v = isf; 60: v = tn; 61: v = rf; 62: v = ea; default: v = eb; endcase
    end
    assign ok = hit == ((c >= 32 && c < 48) ? v : v ^ inv);
endmodule
