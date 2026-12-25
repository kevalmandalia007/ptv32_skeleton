// SKELETON engine for the first hardening run: real v1.1 state (registers, OSR/ISR + counters, timer, divider,
// delay, event latches, pin latch, 4x32 TX/RX FIFOs, config flops) and the real combinational paths
// (ptv_dp, nextpc, misc, pinwin2). Decode is approximate (fields taken straight from the instruction word):
// it is NOT the functional RTL, it only has the right size and the right critical paths:
//   SRAM DOUT -> condition mux -> next PC -> SRAM ADDR (same cycle), SRAM DOUT -> datapath -> registers.
module ptv_engine_skel #(parameter TXA = 1, RXA = 1) (
  input clk, input rst_n, input run,
  input [31:0] ins,                         // {hi, lo} SRAM DOUT
  output [6:0] fetch_addr,                  // -> SRAM ADDR (combinational, as in the HLD)
  output ldst, output st, output [6:0] ldst_addr, output [31:0] st_data, input [31:0] ld_data,
  input [23:0] pads,                        // synchronised pad levels (chip level)
  output reg [23:0] pin_val, output reg [23:0] pin_dir,
  input cfg_we, input [3:0] cfg_a, input [31:0] cfg_d,
  input tx_we, input [31:0] tx_d, input rx_re, output [31:0] rx_q, output [2:0] tx_lvl, rx_lvl,
  output [4:0] rx_tag, input [3:0] rx_served,
  input [47:0] tb, input [7:0] flags, output reg [7:0] flag_set, flag_clr, output reg irq,
  input [31:0] crc_val, output crc_bit, output crc_en);
  // ---------------- state
  reg [6:0] pc; reg [31:0] x, y, z, w, osr, isr, timer; reg [5:0] ocnt, icnt; reg [23:0] acc; reg [3:0] delay;
  reg [1:0] ev; reg [15:0] pin_prev; reg [2:0] st_cnt;
  // config (host-written, static while running)
  reg [23:0] div; reg [4:0] in_base, out_base, set_base, side_base, out_cnt, set_cnt; reg [2:0] side_cnt; reg [9:0] side_roles;
  reg [5:0] othr, ithr; reg [6:0] wrap_top, wrap_bot; reg [2:0] flagxor; reg [15:0] eva_cfg, evb_cfg, pinmode; reg rev_pull, rev_push, apull, apush;
  // FIFOs 4 x 32 each
  reg [31:0] txf [0:(1<<TXA)-1]; reg [TXA:0] txw, txr; reg [4:0] route;
  wire [RXA:0] rxl_i; wire [TXA:0] txl_i = txw - txr;
  // ---------------- fields (approximate decode)
  wire [3:0] op = ins[31:28]; wire e = ins[27]; wire [4:0] side = ins[26:22]; wire [3:0] dly = ins[21:18];
  wire [15:0] pinwin_in; wire tick; wire [31:0] timer_n; wire [24:0] acc_n; wire [3:0] delay_n; wire oe_, if_;
  // Registered copy of (timer == 0). Computing it from 32 bits every clock cost ~8 ns in the slow corner (25 Dec).
  reg tz;
  misc u_misc(.timer(timer), .div(div), .acc(acc), .delay(delay), .ocnt(ocnt), .icnt(icnt), .othr(othr), .ithr(ithr),
              .timer_n(timer_n), .acc_n(acc_n), .tick(tick), .delay_n(delay_n), .tz(), .oe(oe_), .if_(if_));
  wire txne = txw != txr, rxfull;
  wire [6:0] npc; wire take;
  wire busy = (delay != 0) | ~tick | ~run;
  nextpc u_npc(.ins(ins), .pc(pc), .wrap_top(wrap_top), .wrap_bot(wrap_bot), .x(x), .y(y), .z(z), .w(w),
               .osr_bit(osr[0]), .isr_bit(isr[0]), .osr_empty(oe_), .isr_full(if_), .txne(txne), .rxfull(rxfull),
               .pin(pinwin_in), .pin_prev(pin_prev), .flags(flags ^ {5'd0, flagxor}), .timer_zero(tz), .ev_a(ev[0]), .ev_b(ev[1]),
               .osr_pc(osr[6:0]), .delay_busy(busy), .stall_other(op == 4'd4 & ~txne), .next_pc(npc), .take(take));
  assign fetch_addr = npc;
  wire [31:0] wbus, osr_next, isr_next, out_data, osr_load, push_word;
  ptv_dp u_dp(.op(op), .n(ins[13:9]), .src(ins[17:15]), .aop(ins[13:11]), .asel(ins[15:14]), .bi(ins[10]), .bimm(ins[9:0]), .bsel(ins[1:0]),
              .mov_op(ins[11:10]), .simm(ins[14:0]), .cfg_sel(ins[12:10]), .x(x), .y(y), .z(z), .w(w), .osr(osr), .isr(isr),
              .pins(pinwin_in), .ld_data(ld_data), .fifo_word(txf[txr[TXA-1:0]]), .rev_pull(rev_pull), .rev_push(rev_push),
              .timer(timer), .tb_lo(tb[31:0]), .tb_hi(tb[47:32]), .crc(crc_val), .status({rx_lvl, tx_lvl, 2'b0, ev}),
              .wbus(wbus), .osr_next(osr_next), .isr_next(isr_next), .out_data(out_data), .osr_load(osr_load), .push_word(push_word));
  wire [23:0] w_val, side_val;
  pinwin2 u_pw(.wdata(op == 4'd6 ? {1'b0, ins[14:0]} : out_data[15:0]), .side_data(side), .wbase(op == 4'd6 ? set_base : out_base),
               .side_base(side_base), .in_base(in_base), .sync(pads), .w_val(w_val), .side_val(side_val), .in_win(pinwin_in));
  assign ldst = op == 4'd9; assign st = ins[17]; assign ldst_addr = ins[12:6] + x[6:0]; assign st_data = y;
  assign crc_bit = (op == 4'd2) ? pinwin_in[0] : out_data[0]; assign crc_en = (op == 4'd2) | (op == 4'd3);
  wire [3:0] we = (op == 4'd5 || op == 4'd6 || op == 4'd7 || op == 4'd9 || op == 4'd10) ? (4'd1 << ins[16:15]) :
                  (op == 4'd0 && ins[16:13] == 4'b0010) ? (4'd1 << ins[12:11]) : 4'd0;
  wire evsrc_a = eva_cfg[2:0] == 3'd1 ? (pinwin_in[eva_cfg[6:3]] ^ eva_cfg[9]) & (~eva_cfg[14] | (pinwin_in[eva_cfg[13:10]] == eva_cfg[15])) : |(pinwin_in ^ pin_prev);
  wire evsrc_b = evb_cfg[2:0] == 3'd1 ? (pinwin_in[evb_cfg[6:3]] ^ evb_cfg[9]) & (~evb_cfg[14] | (pinwin_in[evb_cfg[13:10]] == evb_cfg[15])) : |(pinwin_in ^ pin_prev);
  integer k;
  always @(posedge clk) begin
    if (!rst_n) begin
      pc <= 0; timer <= 0; tz <= 1'b1; acc <= 0; delay <= 0; ev <= 0; ocnt <= 0; icnt <= 0; txw <= 0; txr <= 0;
      flag_set <= 0; flag_clr <= 0; irq <= 0; pin_prev <= 0; st_cnt <= 0;
    end else begin
      if (cfg_we) case (cfg_a)
        0: div <= cfg_d[23:0];
        1: {in_base, out_base, set_base, side_base, out_cnt, set_cnt} <= cfg_d[29:0];
        2: {side_cnt, side_roles, othr, ithr, rev_pull, rev_push, apull, apush} <= cfg_d[28:0];
        3: {wrap_top, wrap_bot, flagxor} <= cfg_d[16:0];
        4: {evb_cfg, eva_cfg} <= cfg_d;
        5: {route, pinmode} <= cfg_d[20:0];
        6: x <= cfg_d; 7: y <= cfg_d; 8: z <= cfg_d; 9: w <= cfg_d; 10: osr <= cfg_d; 11: isr <= cfg_d; 12: begin timer <= cfg_d; tz <= cfg_d == 0; end
        13: pc <= cfg_d[6:0];
        14: pin_val <= cfg_d[23:0];
        default: pin_dir <= cfg_d[23:0];
      endcase
      if (tx_we) begin txf[txw[TXA-1:0]] <= tx_d; txw <= txw + 1; end
      acc <= acc_n[23:0]; pin_prev <= pinwin_in;
      ev <= ev | {evsrc_b, evsrc_a};
      if (run && tick) begin
        pc <= npc;
        timer <= (op == 4'd6 && ins[17:15] == 3'd6) ? {17'd0, ins[14:0]} : (tz ? 32'd0 : timer_n);
        tz <= (op == 4'd6 && ins[17:15] == 3'd6) ? ins[14:0] == 0 : (tz | (timer == 32'd1));
        delay <= (delay != 0) ? delay_n : dly;
        if (we[0]) x <= wbus; if (we[1]) y <= wbus; if (we[2]) z <= wbus; if (we[3]) w <= wbus;
        if (op == 4'd3) begin osr <= osr_next; ocnt <= ocnt + {1'b0, ins[13:9]}; end
        else if (op == 4'd4 && ins[17] && txne) begin osr <= osr_load; ocnt <= 0; txr <= txr + 1; end
        if (op == 4'd2) begin isr <= isr_next; icnt <= icnt + {1'b0, ins[14:10]}; end
        if (op == 4'd4 && !ins[17] && !rxfull) begin isr <= 0; icnt <= 0; end
        if (take && ins[3]) ev <= 0;
        flag_set <= (op == 4'd8 && ins[17:16] == 2'd0) ? (8'd1 << (ins[15:13] ^ flagxor)) : 8'd0;
        flag_clr <= (op == 4'd8 && ins[17:16] == 2'd1) ? (8'd1 << (ins[15:13] ^ flagxor)) : 8'd0;
        irq <= op == 4'd8 && ins[17:16] == 2'd2;
        for (k = 0; k < 24; k = k + 1) begin
          if (e && side_roles[1:0] == 2'd0 && side_val[k]) pin_val[k] <= side[0];
          if (op == 4'd3 || op == 4'd6) begin if (ins[17]) pin_dir[k] <= w_val[k]; else pin_val[k] <= w_val[k]; end
        end
      end
    end
  end
  assign tx_lvl = 3'(txl_i); assign rx_lvl = 3'(rxl_i);
  // PUSH operand [14:10] = destination tag, 0 = default route (host config)
  ptv_rxq #(.AW(RXA)) u_rxq(.clk(clk), .rst_n(rst_n), .push(run && tick && op == 4'd4 && !ins[17] && !rxfull), .din(push_word),
    .dtag(ins[14:10] != 0 ? ins[14:10] : route), .served(rx_served), .host_pop(rx_re), .q(rx_q), .tag(rx_tag), .full(rxfull), .lvl(rxl_i));
endmodule
