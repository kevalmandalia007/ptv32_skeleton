// PTV-32 protocol engine, ISA v1.3.
//
// One instruction per tick, no pipeline: the SRAM read is the only stage. In a clock where the instruction at pc finishes, the
// address of the next one is on mem_addr before the edge, so its word is on mem_rdata in the next clock.
//
//   mem_rdata -> decode -> condition ----------> next pc -> mem_addr
//                       \-> datapath, pins, FIFOs -> registers at the clock edge
//
// Clock-exact reference: isa/ptv.py. Set-up registers (windows, modes, wrap, divider, events, CRC) are written by the engine
// itself with CFG; the host loads them with a short boot program, so no configuration bus runs across the chip.
`default_nettype none
module ptv_engine (
    input  wire        clk,
    input  wire        rst_n,           // clears everything, set-up included
    input  wire        run,             // 0: stopped, pc = 0, registers and set-up are kept
    input  wire        pause, step,     // debugger: freeze behind the current instruction; one-clock pulse: do one more
    output reg         paused,
    // program / data SRAM, synchronous read; bit 6 of the address selects the borrowed neighbour
    output wire [6:0]  mem_addr,
    output wire [1:0]  mem_we,          // {high half, low half}
    output wire [31:0] mem_wdata,
    input  wire [31:0] mem_rdata,
    // pads
    input  wire [23:0] pads,            // behind the two synchroniser flops
    output wire [15:0] pin_val, pin_od, // {P23, P19..P5}
    output wire [7:0]  pin_dir,         // P12..P5
    // words from the host or other engines, words to them
    input  wire        tx_we,
    input  wire [31:0] tx_data,
    output wire [1:0]  tx_level,
    output wire [31:0] rx_data,
    output wire [4:0]  rx_tag,          // engines still to be served, [4] host
    input  wire [3:0]  rx_served,
    input  wire        rx_host_pop,
    output wire [1:0]  rx_level,
    // chip-wide state
    input  wire [7:0]  flags,
    output wire [7:0]  flag_set, flag_clr,
    input  wire [47:0] timebase,
    output wire        irq,
    output wire [2:0]  irq_cause,
    output reg         halted,          // reserved encoding met; cleared by run = 0
    output reg  [6:0]  pc
);
    localparam [4:0] SPR_DIV = 0, SPR_TIMER = 1, SPR_TB_LO = 2, SPR_TB_HI = 3, SPR_WIN = 4, SPR_MODE = 5, SPR_WRAP = 6, SPR_CRC_POLY = 7,
                     SPR_PINMODE = 10, SPR_EVA = 11, SPR_EVB = 12, SPR_STATUS = 13, SPR_CRC_CTL = 14, SPR_CRC_VAL = 15, SPR_SHIFTCTL = 19;

    // ------------------------------------------------------------ registers
    wire [31:0] x, y, z, w, osr, isr, timer, crc;
    reg  [5:0]  osr_cnt, isr_cnt;       // 0..32 bits shifted out / in
    reg  [3:0]  delay;
    reg         second;                 // LOAD / STORE: second tick to come
    reg         waiting;                // WAIT issued, condition tested on every clock
    reg         pend;                   // IN done, its autopush waits for room
    reg  [1:0]  age;
    reg         ev_a, ev_b, underflow, overflow;
    reg         crc_on, moved, lo_msb;
    reg         ld_busy;                // SRAM data of a LOAD arrives in this clock
    reg  [1:0]  ld_reg, ld_size;

    // ------------------------------------------------------------ set-up registers
    wire [29:0] win;
    wire [25:0] mode;
    wire [21:0] wrap;                   // [6:0] top, [13:7] bottom, [21:14] pins of side-set role 2
    wire [9:0]  thr;
    wire [14:0] eva_cfg, evb_cfg;
    wire [4:0]  in_base = win[4:0], out_base = win[9:5], set_base = win[14:10], side_base = win[19:15], out_count = win[24:20], set_count = win[29:25];
    wire        rev_pull = mode[0], rev_push = mode[1], pull_en = mode[2], pull_block = mode[3], push_en = mode[4], push_block = mode[5];
    wire [2:0]  flagxor  = mode[8:6];
    wire [4:0]  route    = mode[13:9];
    wire        crc_in = mode[14], crc_ones = mode[15];
    wire [9:0]  side_roles = mode[25:16];

    // ------------------------------------------------------------ decode
    wire [31:0] ins = mem_rdata;
    wire is_jmp, is_wait, is_in, is_out, is_push, is_pull, is_mov, is_set, is_alu, is_flag, is_ldst, is_cfg_rd, is_cfg_wr, illegal;
    wire [2:0] s_sel;
    wire [1:0] a_sel;
    wire       invert, t_alu, t_cfg, t_dec, t_field, t_in;
    wire [14:0] imm;
    wire [4:0] n;
    ptv_decode u_dec (.ins(ins), .is_jmp(is_jmp), .is_wait(is_wait), .is_in(is_in), .is_out(is_out), .is_push(is_push), .is_pull(is_pull),
        .is_mov(is_mov), .is_set(is_set), .is_alu(is_alu), .is_flag(is_flag), .is_ldst(is_ldst), .is_cfg_rd(is_cfg_rd), .is_cfg_wr(is_cfg_wr),
        .illegal(illegal), .s_sel(s_sel), .a_sel(a_sel), .imm(imm), .invert(invert), .n(n),
        .t_alu(t_alu), .t_cfg(t_cfg), .t_dec(t_dec), .t_field(t_field), .t_in(t_in));
    wire [3:0] dst4  = ins[17:14];                      // OUT
    wire [2:0] dst3  = ins[17:15];                      // MOV, SET
    wire [4:0] spr   = ins[14:10];
    wire       is_ld = is_ldst & !ins[17], is_st = is_ldst & ins[17];

    // ------------------------------------------------------------ issue
    wire tick, timer_zero;
    wire active = run & (&age) & !halted & !paused;     // first instruction on the 4th clock after run (D44)
    wire slot   = active & tick & !waiting & !pend & !second & delay == 4'd0;
    wire exec   = slot & !illegal;
    wire tested = exec | (active & waiting);            // JMP / WAIT condition counts in this clock

    // ------------------------------------------------------------ inputs, events, condition
    wire [15:0] pins, was;
    wire        hit_a, hit_b, cond;
    wire        ev_a_now = ev_a | hit_a, ev_b_now = ev_b | hit_b;       // an event is seen in the clock of its edge
    wire        tx_ne = |tx_level, rx_full = rx_level[1];
    // bits still to go before the OSR is empty / the ISR is full; threshold 0 and "no auto" both mean 32
    wire [4:0]  out_t = thr[9:5] & {5{pull_en}}, in_t = thr[4:0] & {5{push_en}};
    wire [6:0]  out_left  = {1'b0, out_t == 5'd0, out_t} - {1'b0, osr_cnt};
    wire [6:0]  in_left   = {1'b0, in_t == 5'd0, in_t} - {1'b0, isr_cnt};
    wire        osr_empty = out_left[6] | out_left[5:0] == 6'd0;
    wire        isr_full  = in_left[6] | in_left[5:0] == 6'd0;
    ptv_cond u_cond (.inv(ins[17]), .code(ins[16:11]), .x(x), .y(y), .z(z), .w(w), .osr_bit(osr[0]), .isr_bit(isr[0]),
        .osr_empty(osr_empty), .isr_full(isr_full), .tx_ne(tx_ne), .rx_full(rx_full), .timer_zero(timer_zero), .ev_a(ev_a_now), .ev_b(ev_b_now),
        .pin(pins), .was(was), .blind(moved), .flags(flags), .flagxor(flagxor), .hit(cond));
    wire escape = (ins[2] & timer_zero) | (ins[3] & ev_a_now);

    // ------------------------------------------------------------ FIFO traffic
    wire [31:0] tx_head, tx_refill;
    wire crc_busy;
    wire dry      = pull_en & osr_empty & !tx_ne;                       // autopull finds nothing
    wire from_osr = !(pull_en & osr_empty & tx_ne);                     // otherwise OUT takes its bits straight from the FIFO
    wire bypass   = is_out & !from_osr;
    wire if_pull  = !ins[15] | osr_empty;
    wire if_push  = !ins[15] | isr_full;
    wire crc_spr  = spr == SPR_CRC_POLY | spr == SPR_CRC_CTL | spr == SPR_CRC_VAL;

    // An instruction that has to wait is issued again on the next tick. Everything here but the opcode is known early in the
    // clock; the one late case, an IN whose autopush finds the FIFO full, has its own path below because the sample counts.
    wire out_wait  = (crc_busy & crc_on & !crc_in) | (dry & pull_block);
    wire in_wait   = crc_busy & crc_on & crc_in;
    wire stall     = (is_out & out_wait) | (is_in & in_wait) | (is_pull & if_pull & !tx_ne & ins[16]) |
                     (is_push & if_push & rx_full & ins[16]) | ((is_cfg_rd | is_cfg_wr) & crc_spr & crc_busy);
    wire do_       = exec & !stall;                     // instruction takes effect

    // shift counters: one adder, OUT and IN never meet
    wire [5:0] cnt_old = is_out ? osr_cnt & {6{!bypass}} : isr_cnt;
    wire [6:0] cnt_sum = {1'b0, cnt_old} + {1'b0, n == 5'd0, n};
    wire       cnt_32  = |cnt_sum[6:5];
    wire [5:0] cnt_new = {cnt_32, cnt_sum[4:0] & {5{!cnt_32}}};
    // threshold reached: n >= bits left, which is ready before the instruction is
    wire [5:0] out_need  = osr_empty ? {out_t == 5'd0, out_t} : out_left[5:0];      // an empty OSR is refilled first
    wire [5:0] n_out     = {ins[13:9] == 5'd0, ins[13:9]}, n_in = {ins[14:10] == 5'd0, ins[14:10]};
    wire       refill    = is_out & pull_en & n_out >= out_need & (osr_empty ? tx_level[1] : tx_ne);   // next word at once (D40)
    wire       autopush  = is_in & push_en & (in_left[6] | n_in >= in_left[5:0]);

    wire in_shift  = do_ & is_in;                       // an IN samples at issue even if its push has to wait (D37)
    wire in_pend   = in_shift & autopush & rx_full & push_block;
    wire pend_push = active & tick & pend & !rx_full;
    wire isr_leave = pend_push | (do_ & is_push & if_push) | (in_shift & autopush & !(rx_full & push_block));   // handed over, or dropped
    wire rx_push   = isr_leave & !rx_full;
    wire osr_take  = do_ & (refill | (is_pull & if_pull & tx_ne));

    // ------------------------------------------------------------ next address
    wire       wake   = active & waiting & (cond | escape);
    wire       ends   = !stall & !is_wait & !in_pend | is_wait & (cond | escape);
    wire       done   = tested & ends | pend_push;
    wire       branch = cond ? is_jmp : is_wait;        // a WAIT that ends without its condition was an escape
    wire [31:0] mv;
    // OUT PC does not use the source bus: its target would be the last thing to arrive at the SRAM
    wire [6:0] osr_pc = from_osr ? osr[6:0] : tx_head[6:0];
    wire [6:0] out_pc;
    genvar k;
    generate for (k = 0; k < 7; k = k + 1) begin : op assign out_pc[k] = osr_pc[k] & (n_out > k); end endgenerate
    wire [6:0] seq    = pc == wrap[6:0] ? wrap[13:7] : pc + 7'd1;
    // Address of the next word. It does not look at "illegal", which is decoded from the whole word: such a word halts the engine,
    // so what the SRAM reads then does not matter. pc itself stays on the word for the host to see.
    wire       move   = (slot | (active & waiting)) & ends | pend_push;
    wire [6:0] pc_nxt = !move ? pc : branch ? ins[10:4] : (is_out & dst4 == 4'd6) ? out_pc : seq;
    wire [6:0] ls_addr;
    wire       ls_now = exec & is_ldst;                  // never stalls
    assign mem_addr = slot & is_ldst ? ls_addr : pc_nxt; // an illegal one halts the engine, its address does not matter

    // ------------------------------------------------------------ datapath
    wire [31:0] src, shr, isr_in, result;
    wire [15:0] tb_hi  = timebase[47:32] - {15'd0, lo_msb & !timebase[31]};         // as it was at the TB_LO read (D58)
    reg  [31:0] cfg_rdata;
    always @* case (spr[3:0])
        4'd1:    cfg_rdata = timer;
        4'd2:    cfg_rdata = timebase[31:0];
        4'd3:    cfg_rdata = {16'd0, tb_hi};
        4'd15:   cfg_rdata = crc;
        default: cfg_rdata = {23'd0, rx_level, 1'b0, tx_level, overflow, underflow, ev_b_now, ev_a_now};
    endcase
    ptv_datapath u_dp (.t_alu(t_alu), .t_cfg(t_cfg), .t_dec(t_dec), .t_field(t_field), .t_in(t_in),
        .give_isr(is_push | pend), .ld_busy(ld_busy), .ld_size(ld_size), .mem_rdata(mem_rdata), .s_sel(s_sel), .a_sel(a_sel), .invert(invert), .imm(imm), .alu_op(ins[13:11]), .mov_rev(is_mov & ins[11]), .base_sel(ins[14:13]), .offset(ins[12:6]), .n(n),
        .x(x), .y(y), .z(z), .w(w), .isr(isr), .osr(bypass ? tx_head : osr), .pins(pins), .cfg_rdata(cfg_rdata),
        .src(src), .mv(mv), .shr(shr), .isr_in(isr_in), .addr(ls_addr), .result(result));

    assign mem_wdata = {ins[5] ? src[15:0] : src[31:16], src[15:0]};    // STORE.hi writes the low half of the register
    assign mem_we    = {2{ls_now & is_st}} & {!ins[4], !ins[5]};

    // ------------------------------------------------------------ X, Y, Z, W
    // LOAD data comes one clock after the address, when no other instruction can write
    reg         wr_reg;
    reg  [1:0]  wr_num;
    always @* begin
        wr_num = is_alu ? ins[17:16] : is_cfg_rd ? ins[16:15] : ins[12:11];
        // OUT, MOV and SET number the registers 1..4
        if (is_out)          wr_num = {dst4[2] | &dst4[1:0], !dst4[0]};
        if (is_mov | is_set) wr_num = {dst3[2] | &dst3[1:0], !dst3[0]};
        wr_reg = is_alu | is_cfg_rd | (is_jmp & ins[16:13] == 4'b0010) | (is_out & dst4 >= 4'd1 & dst4 <= 4'd4) |
                 ((is_mov | is_set) & dst3 >= 3'd1 & dst3 <= 3'd4);
    end
    wire [1:0] wb_num = ld_busy ? ld_reg : wr_num;
    wire       wb_en  = ld_busy | (do_ & wr_reg);
    ptv_reg u_x (.clk(clk), .rst_n(rst_n), .en(wb_en & wb_num == 2'd0), .d(result), .q(x));
    ptv_reg u_y (.clk(clk), .rst_n(rst_n), .en(wb_en & wb_num == 2'd1), .d(result), .q(y));
    ptv_reg u_z (.clk(clk), .rst_n(rst_n), .en(wb_en & wb_num == 2'd2), .d(result), .q(z));
    ptv_reg u_w (.clk(clk), .rst_n(rst_n), .en(wb_en & wb_num == 2'd3), .d(result), .q(w));

    // ------------------------------------------------------------ OSR, ISR
    wire osr_shift = do_ & is_out;
    wire osr_mov   = do_ & ((is_mov & dst3 == 3'd7) | (is_pull & if_pull));     // PULL on an empty FIFO: X
    ptv_reg u_osr (.clk(clk), .rst_n(rst_n), .en(osr_shift | osr_mov), .d(osr_take ? tx_refill : is_out ? shr : mv), .q(osr));

    wire isr_out = do_ & is_out & dst4 == 4'd9;
    wire isr_mov = do_ & is_mov & dst3 == 3'd6;
    wire [31:0] isr_nxt = is_in ? isr_in : mv;
    ptv_reg u_isr (.clk(clk), .rst_n(rst_n), .en(in_shift | isr_leave | isr_out | isr_mov), .d(isr_nxt & {32{!isr_leave}}), .q(isr));

    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin osr_cnt <= 6'd32; isr_cnt <= 6'd0; end
        else begin
            if (osr_take | osr_mov)       osr_cnt <= 6'd0;
            else if (osr_shift)           osr_cnt <= cnt_new;
            if (isr_leave | isr_mov)      isr_cnt <= 6'd0;
            else if (in_shift)            isr_cnt <= cnt_new;
            else if (isr_out)             isr_cnt <= {n == 5'd0, n};
        end

    // ------------------------------------------------------------ FIFOs
    ptv_txq u_txq (.clk(clk), .rst_n(rst_n), .we(tx_we), .reverse(rev_pull), .din(tx_data), .pop_head(do_ & bypass), .pop_refill(osr_take),
        .head(tx_head), .refill(tx_refill), .level(tx_level));
    wire [31:0] leave_rev;                              // isr_in is the word that leaves: after the shift of an IN, or the ISR as it is
    genvar i;
    generate for (i = 0; i < 32; i = i + 1) begin : lr assign leave_rev[i] = isr_in[31 - i]; end endgenerate
    ptv_rxq u_rxq (.clk(clk), .rst_n(rst_n), .push(rx_push), .din(rev_push ? leave_rev : isr_in),
        .dtag(is_push & |ins[14:10] ? ins[14:10] : route), .served(rx_served), .host_pop(rx_host_pop), .q(rx_data), .tag(rx_tag), .level(rx_level));

    // ------------------------------------------------------------ CFG writes
    wire cfg_we = do_ & is_cfg_wr;
    wire timer_we = (do_ & is_out & dst4 == 4'd8) | (do_ & is_set & dst3 == 3'd6) | (cfg_we & spr == SPR_TIMER);
    ptv_reg #(.W(30))                      u_win  (.clk(clk), .rst_n(rst_n), .en(cfg_we & spr == SPR_WIN),      .d(mv[29:0]), .q(win));
    ptv_reg #(.W(26), .RST(26'h3FF2000))   u_mode (.clk(clk), .rst_n(rst_n), .en(cfg_we & spr == SPR_MODE),     .d(mv[25:0]), .q(mode));
    ptv_reg #(.W(22), .RST(22'h00007F))    u_wrap (.clk(clk), .rst_n(rst_n), .en(cfg_we & spr == SPR_WRAP),     .d(mv[21:0]), .q(wrap));
    ptv_reg #(.W(10))                      u_thr  (.clk(clk), .rst_n(rst_n), .en(cfg_we & spr == SPR_SHIFTCTL), .d(mv[9:0]),  .q(thr));
    ptv_reg #(.W(15))                      u_eva  (.clk(clk), .rst_n(rst_n), .en(cfg_we & spr == SPR_EVA),      .d({mv[15:3], mv[1:0]}), .q(eva_cfg));
    ptv_reg #(.W(15))                      u_evb  (.clk(clk), .rst_n(rst_n), .en(cfg_we & spr == SPR_EVB),      .d({mv[15:3], mv[1:0]}), .q(evb_cfg));

    ptv_crc u_crc (.clk(clk), .rst_n(rst_n), .feed(do_ & crc_on & (crc_in ? is_in : is_out)), .n(n), .data(mv),
        .poly_we(cfg_we & spr == SPR_CRC_POLY), .load(cfg_we & spr == SPR_CRC_VAL), .preset(cfg_we & spr == SPR_CRC_CTL & mv[1]),
        .ones(crc_ones), .wdata(mv), .crc(crc), .busy(crc_busy));

    ptv_tick u_tick (.clk(clk), .rst_n(rst_n), .hold(!(run & (&age))), .rephase(wake), .div_we(cfg_we & spr == SPR_DIV), .timer_we(timer_we),
        .timer_en(active & tick & !(slot & illegal)), .wdata(mv), .tick(tick), .timer(timer), .timer_zero(timer_zero));

    // ------------------------------------------------------------ pins
    wire w_out = do_ & is_out, w_set = do_ & is_set, w_mov = do_ & is_mov;
    ptv_pins u_pins (.clk(clk), .rst_n(rst_n), .pads(pads), .in_base(in_base), .out_base(out_base), .set_base(set_base), .side_base(side_base),
        .out_count(out_count), .set_count(set_count), .side_roles(side_roles), .turn(wrap[21:14]), .side_en(exec & ins[27]), .side(ins[26:22]),
        .we_val((w_out & dst4 == 4'd0) | ((w_set | w_mov) & dst3 == 3'd0)), .we_dir((w_out & dst4 == 4'd5) | ((w_set | w_mov) & dst3 == 3'd5)),
        .we_od(cfg_we & spr == SPR_PINMODE), .sel_set(is_set), .sel_out(is_out), .n(n), .wdata(mv[15:0]), .no_history(moved),
        .eva_cfg(eva_cfg), .evb_cfg(evb_cfg), .in_win(pins), .was(was), .hit_a(hit_a), .hit_b(hit_b),
        .pin_val(pin_val), .pin_od(pin_od), .pin_dir(pin_dir));

    // ------------------------------------------------------------ flags, events, interrupt
    wire       consume  = tested & cond & ((is_jmp & ins[3]) | (is_wait & ins[1]));
    wire       use_flag = ins[16:14] == 3'b110;
    wire [2:0] flag_num = (is_flag ? ins[15:13] : ins[13:11]) ^ flagxor;
    wire [7:0] flag_dec = 8'd1 << flag_num;
    wire       do_flag  = do_ & is_flag;
    assign flag_set  = flag_dec & {8{do_flag & ins[17:16] == 2'd0}};
    assign flag_clr  = flag_dec & {8{(do_flag & ins[17:16] == 2'd1) | (consume & use_flag)}};
    assign irq       = do_flag & ins[17];
    assign irq_cause = ins[15:13];
    wire w1c = cfg_we & spr == SPR_STATUS;
    wire use_ev = &ins[16:12];

    // ------------------------------------------------------------ control state
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            pc <= 7'd0; age <= 2'd0; delay <= 4'd0; second <= 1'b0; waiting <= 1'b0; pend <= 1'b0; halted <= 1'b0; paused <= 1'b0;
            ev_a <= 1'b0; ev_b <= 1'b0; underflow <= 1'b0; overflow <= 1'b0;
            crc_on <= 1'b0; moved <= 1'b0; lo_msb <= 1'b0; ld_busy <= 1'b0; ld_reg <= 2'd0; ld_size <= 2'd0;
        end else if (!run) begin
            pc <= 7'd0; age <= 2'd0; delay <= 4'd0; second <= 1'b0; waiting <= 1'b0; pend <= 1'b0; halted <= 1'b0; paused <= pause;
            ev_a <= 1'b0; ev_b <= 1'b0; ld_busy <= 1'b0;
        end else begin
            if (!(&age)) age <= age + 2'd1;
            if (done) pc <= pc_nxt;
            if (slot & illegal) halted <= 1'b1;
            paused <= pause & (paused ? !step : done);
            if (active) begin
                waiting <= (exec | waiting) & is_wait & !(cond | escape);
                pend    <= pend ? !pend_push : in_pend;
                if (done) begin
                    delay  <= ins[21:18];
                    second <= is_ldst;
                end else if (tick & !waiting & !pend) begin
                    second <= 1'b0;
                    if (!second & delay != 4'd0) delay <= delay - 4'd1;
                end
                ev_a <= ev_a_now & !(consume & use_ev & !ins[11]) & !(w1c & mv[0]);
                ev_b <= ev_b_now & !(consume & use_ev &  ins[11]) & !(w1c & mv[1]);
            end
            if (w1c & mv[2])                                       underflow <= 1'b0;
            else if (do_ & (is_out ? dry : is_pull & if_pull & !tx_ne)) underflow <= 1'b1;
            if (w1c & mv[3])                                       overflow  <= 1'b0;
            else if (isr_leave & rx_full)                          overflow  <= 1'b1;
            if (cfg_we & spr == SPR_CRC_CTL) crc_on <= mv[0];
            moved   <= cfg_we & spr == SPR_WIN;
            if (do_ & is_cfg_rd & spr == SPR_TB_LO) lo_msb <= timebase[31];
            ld_busy <= do_ & is_ld;
            if (do_ & is_ld) begin ld_reg <= ins[16:15]; ld_size <= ins[5:4]; end
        end
    wire _unused = &{1'b0, SPR_TB_HI};
endmodule
`default_nettype wire
