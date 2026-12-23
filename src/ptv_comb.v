// Combinational engine blocks, measured in isa_final/04 and 06 (IHP slow corner). Skeleton use.
module nextpc(input [31:0] ins, input [6:0] pc, wrap_top, wrap_bot,
              input [31:0] x, y, z, w, input osr_bit, isr_bit, osr_empty, isr_full, txne, rxfull,
              input [15:0] pin, pin_prev, input [7:0] flags, input timer_zero, ev_a, ev_b,
              input [6:0] osr_pc, input delay_busy, stall_other, output [6:0] next_pc, output take);
  wire [3:0] op = ins[31:28];
  wire inv = ins[17]; wire [5:0] c = ins[16:11]; wire [6:0] tgt = ins[10:4]; wire [1:0] esc = ins[3:2];
  wire [3:0] nz = {|w, |z, |y, |x};
  wire [3:0] sg = {w[31], z[31], y[31], x[31]};
  wire [15:0] rise = pin & ~pin_prev, fall = ~pin & pin_prev;
  reg cv;
  always @* begin
    casez (c)
      6'b000000: cv = 1'b1;  6'b000001: cv = osr_bit;  6'b000010: cv = isr_bit;  6'b000011: cv = 1'b0;
      6'b0001??: cv = ~nz[c[1:0]];          // REG == 0
      6'b0010??: cv = nz[c[1:0]];           // REG-- (test != 0)
      6'b0011??: cv = sg[c[1:0]];           // REG < 0
      6'b01????: cv = pin[c[3:0]];
      6'b10????: cv = inv ? fall[c[3:0]] : rise[c[3:0]];
      6'b110???: cv = flags[c[2:0]];
      6'b111000: cv = timer_zero; 6'b111001: cv = (x == y); 6'b111010: cv = osr_empty; 6'b111011: cv = isr_full;
      6'b111100: cv = txne; 6'b111101: cv = rxfull; 6'b111110: cv = ev_a; default: cv = ev_b;
    endcase
  end
  wire cond = (c[5:4] == 2'b10) ? cv : cv ^ inv;
  wire is_jmp = op == 4'd0, is_wait = op == 4'd1, is_outpc = (op == 4'd3) && (ins[17:14] == 4'd6);
  wire escape = is_wait & ~cond & ((esc[0] & timer_zero) | (esc[1] & ev_a));
  wire [6:0] seq = (pc == wrap_top) ? wrap_bot : pc + 7'd1;
  wire hold = delay_busy | stall_other | (is_wait & ~cond & ~escape);
  assign take = (is_jmp & cond) | escape;
  assign next_pc = hold ? pc : take ? tgt : is_outpc ? osr_pc : seq;
endmodule

module rot24(input [23:0] v, input [4:0] k, output [23:0] o);   // rotate left by k mod 24 (k < 24)
  wire [23:0] s0 = k[0] ? {v[22:0], v[23]} : v;
  wire [23:0] s1 = k[1] ? {s0[21:0], s0[23:22]} : s0;
  wire [23:0] s2 = k[2] ? {s1[19:0], s1[23:20]} : s1;
  wire [23:0] s3 = k[3] ? {s2[15:0], s2[23:16]} : s2;
  assign o = k[4] ? {s3[7:0], s3[23:8]} : s3;
endmodule

module misc(input [31:0] timer, input [23:0] div, acc, input [3:0] delay, input [5:0] ocnt, icnt, othr, ithr,
            output [31:0] timer_n, output [24:0] acc_n, output tick, output [3:0] delay_n, output tz, oe, if_);
  assign timer_n = timer - 1; assign tz = timer == 0;
  wire [24:0] a2 = acc + 25'd256; assign tick = a2 >= {1'b0, div}; assign acc_n = tick ? a2 - div : a2;
  assign delay_n = delay - 1; assign oe = ocnt >= othr; assign if_ = icnt >= ithr;
endmodule

module pinwin2(input [15:0] wdata, input [4:0] side_data, input [4:0] wbase, side_base, in_base, input [23:0] sync,
               output [23:0] w_val, side_val, output [15:0] in_win);   // OUT/SET/MOV share one rotator; masks are config flops
  rot24 r0({8'd0, wdata}, wbase, w_val); rot24 r1({19'd0, side_data}, side_base, side_val);
  wire [23:0] back; rot24 r2(sync, (5'd24 - in_base) % 24, back); assign in_win = back[15:0];
endmodule

