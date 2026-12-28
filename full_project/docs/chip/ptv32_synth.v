// ================================================================================================================================
// PTV-32 protocol emulator chip: complete, synthesisable, one file.          Frozen design of 28 Dec 2026 (decision D80).
//
//   TOP MODULE   tt_um_kevalmandalia007_ptv32
//   CLOCK        clk, 60 MHz (16.667 ns). The only clock.      SDC:  create_clock -name clk -period 16.667 [get_ports clk]
//   RESET        rst_n, active low, asynchronous; released on the clock inside the chip
//   LANGUAGE     Verilog-2001, no vendor cells and no simulation constructs in the default mode
//
// The 19 design files are the frozen ones, unchanged. The last section is the 64 x 16 memory (used 8 times) as plain Verilog.
//
// MODES (nothing to set for FPGA tools or a generic library)
//   default                    everything in plain Verilog; memories become RAM blocks, or 8,192 flops if your library has no RAM
//   `define PTV_SRAM_MACRO     memories are empty boxes: for IHP's macro RM_IHPSG13_1P_64x16_c2, or to see the area of the logic alone
//   `define PTV_ICG            clock-gate cells of the IHP library instead of enable multiplexers  (needs the IHP sg13cmos5l library)
//   `define PTV_CELLS          hand-mapped adder carry tree in IHP cells                            (needs the IHP sg13cmos5l library)
//   The real chip is built with all three.
//
// HIERARCHY (instances)
//   tt_um_kevalmandalia007_ptv32
//     core : ptv_core                       wiring, reset synchroniser, 48-bit time base
//       u_pads : ptv_pads                   input synchronisers, spike filter, pad ownership
//       u_host : ptv_host                   registers, flags, interrupt line        u_link : ptv_hlink (4-wire serial link)
//       u_bus  : ptv_bus                    the 32-bit bus                          u_link : ptv_link  (engine-to-engine arbiter)
//       e[0..3].u : ptv_engine              four equal engines: decoder, conditions, datapath, adder, divider, pins, CRC, FIFOs
//       m[0..1].u : ptv_mempair             program memory ports, lending a stopped neighbour's memory
//     sram_e0..e3_lo / _hi                  program memory, 64 x 32 bits per engine
//
// CONTENTS (line: file)
//      50: chip/rtl/project.v   (Top level: Tiny Tapeout pins, core, eight SRAM macros)
//      92: host/rtl/ptv_core.v   (Wiring of the chip: engines, bus, host, memories, pads)
//     150: rtl/ptv_engine.v   (One engine (four identical copies on the chip))
//     469: rtl/ptv_decode.v   (Engine: instruction decoder)
//     558: rtl/ptv_cond.v   (Engine: the 64 conditions)
//     603: rtl/ptv_datapath.v   (Engine: registers, shifters, ALU)
//     711: rtl/ptv_add32.v   (Engine: 32-bit adder)
//     801: rtl/ptv_tick.v   (Engine: clock divider)
//     841: rtl/ptv_pins.v   (Engine: pin windows and side-set)
//     974: rtl/ptv_crc.v   (Engine: CRC unit)
//    1016: rtl/ptv_txq.v   (Engine: TX FIFO)
//    1050: rtl/ptv_rxq.v   (Engine: RX FIFO)
//    1088: host/rtl/ptv_host.v   (Host block: registers, flags, interrupt)
//    1173: host/rtl/ptv_hlink.v   (Host block: 4-wire serial link)
//    1239: host/rtl/ptv_bus.v   (The 32-bit bus between engines and host)
//    1284: rtl/ptv_link.v   (Engine-to-engine arbiter)
//    1314: host/rtl/ptv_mempair.v   (Program memory ports, borrowing)
//    1356: host/rtl/ptv_pads.v   (Pad synchronisers, spike filter, ownership)
//    1405: rtl/ptv_reg.v   (Register with enable (clock gated on the chip))
//    1452: memory   (64 x 16 bits, one port, synchronous: same ports and behaviour as IHP's SRAM macro)

// ====================================================================================================
// FILE: chip/rtl/project.v   (Top level: Tiny Tapeout pins, core, eight SRAM macros)
// ====================================================================================================
/*
 * PTV-32: a reprogrammable protocol emulator. Top level for Tiny Tapeout (IHP SG13CMOS5L, 8x4 tiles, 60 MHz).
 * SPDX-License-Identifier: Apache-2.0
 *
 * Four PTV-32 engines (ptv_engine), one 32-bit bus between them and the host (ptv_bus), a 4-wire host link (ptv_host),
 * pad logic (ptv_pads) and, here, the program memories: 64 x 32 bits per engine, each made of two IHP SRAM macros.
 * Host: ui_in[7] CS, ui_in[6] SCK, ui_in[5] MOSI, uo_out[7] MISO / interrupt. The other 20 pads belong to the protocols.
 */
`default_nettype none
module tt_um_kevalmandalia007_ptv32 (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,       // 1 = drive
    input  wire       ena,          // always 1 while the design has power
    input  wire       clk,
    input  wire       rst_n
);
    wire [23:0]  a;                 // word address, 6 bits per engine
    wire [7:0]   w;                 // write enable, {high half, low half} per engine
    wire [127:0] d, q;
    ptv_core core (.clk(clk), .rst_n(rst_n), .ui_in(ui_in), .uio_in(uio_in), .uo_out(uo_out), .uio_out(uio_out), .uio_oe(uio_oe),
        .s_addr(a), .s_we(w), .s_wdata(d), .s_rdata(q));

    // The instance names are used by the floorplan in config.json. A_DLY must be tied high (macro data sheet).
    RM_IHPSG13_1P_64x16_c2 sram_e0_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[0]), .A_REN(!w[0]), .A_ADDR(a[5:0]),   .A_DIN(d[15:0]),    .A_DLY(1'b1), .A_DOUT(q[15:0]));
    RM_IHPSG13_1P_64x16_c2 sram_e0_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[1]), .A_REN(!w[1]), .A_ADDR(a[5:0]),   .A_DIN(d[31:16]),   .A_DLY(1'b1), .A_DOUT(q[31:16]));
    RM_IHPSG13_1P_64x16_c2 sram_e1_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[2]), .A_REN(!w[2]), .A_ADDR(a[11:6]),  .A_DIN(d[47:32]),   .A_DLY(1'b1), .A_DOUT(q[47:32]));
    RM_IHPSG13_1P_64x16_c2 sram_e1_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[3]), .A_REN(!w[3]), .A_ADDR(a[11:6]),  .A_DIN(d[63:48]),   .A_DLY(1'b1), .A_DOUT(q[63:48]));
    RM_IHPSG13_1P_64x16_c2 sram_e2_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[4]), .A_REN(!w[4]), .A_ADDR(a[17:12]), .A_DIN(d[79:64]),   .A_DLY(1'b1), .A_DOUT(q[79:64]));
    RM_IHPSG13_1P_64x16_c2 sram_e2_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[5]), .A_REN(!w[5]), .A_ADDR(a[17:12]), .A_DIN(d[95:80]),   .A_DLY(1'b1), .A_DOUT(q[95:80]));
    RM_IHPSG13_1P_64x16_c2 sram_e3_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[6]), .A_REN(!w[6]), .A_ADDR(a[23:18]), .A_DIN(d[111:96]),  .A_DLY(1'b1), .A_DOUT(q[111:96]));
    RM_IHPSG13_1P_64x16_c2 sram_e3_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(w[7]), .A_REN(!w[7]), .A_ADDR(a[23:18]), .A_DIN(d[127:112]), .A_DLY(1'b1), .A_DOUT(q[127:112]));

    wire _unused = &{ena, 1'b0};
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: host/rtl/ptv_core.v   (Wiring of the chip: engines, bus, host, memories, pads)
// ====================================================================================================
// The chip without its memories: four engines, bus, host block, program memory ports, flags, time base, pads.
// Wiring only, apart from the reset synchroniser and the time base. The memories (64 x 32, one per engine) connect to s_*.
`default_nettype none
module ptv_core (
    input  wire         clk, rst_n,          // rst_n straight from the pad
    input  wire [7:0]   ui_in, uio_in,
    output wire [7:0]   uo_out, uio_out, uio_oe,
    output wire [23:0]  s_addr,
    output wire [7:0]   s_we,                // {high half, low half} per memory
    output wire [127:0] s_wdata,
    input  wire [127:0] s_rdata
);
    reg [1:0] rs;                            // assert at once, release on the clock
    always @(posedge clk or negedge rst_n) if (!rst_n) rs <= 2'b00; else rs <= {rs[0], 1'b1};
    wire rn = rs[1];
    reg [47:0] tb;
    always @(posedge clk or negedge rn) if (!rn) tb <= 48'd0; else tb <= tb + 48'd1;

    wire [23:0]  pads;
    wire [31:0]  owner, dir, bus, h_data, rx_sel, fset, fclr;
    wire [63:0]  val, od;
    wire [127:0] rx, mwd, mrd;
    wire [27:0]  maddr, pc;
    wire [19:0]  tags;
    wire [15:0]  served;
    wire [11:0]  cause;
    wire [7:0]   mwe, txl, flags;
    wire [5:0]   h_addr;
    wire [3:0]   run, pause, step, on, irq, halted, paused, room, bus_to, h_we;
    wire [1:0]   h_eng, clash;
    wire         miso, h_word, h_push, h_pop, overrun;
    wire [3:0]   rx_word = {tags[19], tags[14], tags[9], tags[4]};

    ptv_pads u_pads (.clk(clk), .rst_n(rn), .ui_in(ui_in), .uio_in(uio_in), .uo_out(uo_out), .uio_out(uio_out), .uio_oe(uio_oe), .miso(miso), .owner(owner), .val(val), .od(od), .dir(dir), .pads(pads));
    ptv_host u_host (.clk(clk), .rst_n(rn), .cs(pads[22]), .sck(pads[21]), .mosi(pads[20]), .miso(miso), .h_word(h_word), .h_push(h_push), .h_pop(h_pop), .h_eng(h_eng), .h_data(h_data), .rx_sel(rx_sel), .room(room), .overrun(overrun),
        .mem_we(h_we), .mem_addr(h_addr), .mem_clash(|clash), .run(run), .pause(pause), .step(step), .on(on), .irq(irq), .halted(halted), .paused(paused), .rx_word(rx_word), .irq_cause(cause), .pc(pc), .tx_level(txl),
        .owner(owner), .flag_set(fset[7:0] | fset[15:8] | fset[23:16] | fset[31:24]), .flag_clr(fclr[7:0] | fclr[15:8] | fclr[23:16] | fclr[31:24]), .flags(flags));
    ptv_bus  u_bus  (.clk(clk), .rst_n(rn), .rx_data(rx), .rx_tag(tags), .tx_level(txl), .h_word(h_word), .h_push(h_push), .h_pop(h_pop), .h_eng(h_eng), .h_data(h_data), .rx_sel(rx_sel), .room(room), .rx_served(served), .bus(bus), .bus_to(bus_to), .overrun(overrun));
    genvar k;
    generate
        for (k = 0; k < 4; k = k + 1) begin : e
            ptv_engine u (.clk(clk), .rst_n(on[k]), .run(run[k]), .pause(pause[k]), .step(step[k]), .paused(paused[k]),
                .mem_addr(maddr[7*k +: 7]), .mem_we(mwe[2*k +: 2]), .mem_wdata(mwd[32*k +: 32]), .mem_rdata(mrd[32*k +: 32]),
                .pads(pads), .pin_val(val[16*k +: 16]), .pin_od(od[16*k +: 16]), .pin_dir(dir[8*k +: 8]),
                .tx_we(bus_to[k]), .tx_data(bus), .tx_level(txl[2*k +: 2]), .rx_data(rx[32*k +: 32]), .rx_tag(tags[5*k +: 5]), .rx_served(served[4*k +: 4]), .rx_host_pop(h_pop & h_eng == k), .rx_level(),
                .flags(flags), .flag_set(fset[8*k +: 8]), .flag_clr(fclr[8*k +: 8]), .timebase(tb), .irq(irq[k]), .irq_cause(cause[3*k +: 3]), .halted(halted[k]), .pc(pc[7*k +: 7]));
        end
        for (k = 0; k < 2; k = k + 1) begin : m
            ptv_mempair u (.clk(clk), .rst_n(rn), .run(run[2*k +: 2]), .halted(halted[2*k +: 2]), .addr(maddr[14*k +: 14]), .we(mwe[4*k +: 4]), .wdata(mwd[64*k +: 64]), .rdata(mrd[64*k +: 64]), .h_we(h_we[2*k +: 2]), .h_addr(h_addr), .h_data(bus), .clash(clash[k]),
                .s_addr(s_addr[12*k +: 12]), .s_we(s_we[4*k +: 4]), .s_wdata(s_wdata[64*k +: 64]), .s_rdata(s_rdata[64*k +: 64]));
        end
    endgenerate
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_engine.v   (One engine (four identical copies on the chip))
// ====================================================================================================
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

// ====================================================================================================
// FILE: rtl/ptv_decode.v   (Engine: instruction decoder)
// ====================================================================================================
// Instruction decoder: operand steering for the datapath and detection of reserved encodings.
// Field layout: isa_final/05_FINAL_ISA_SPEC.md, section 3.
`default_nettype none
module ptv_decode (
    input  wire [31:0] ins,
    output wire is_jmp, is_wait, is_in, is_out, is_push, is_pull, is_mov, is_set, is_alu, is_flag, is_ldst, is_cfg_rd, is_cfg_wr,
    output wire illegal,
    // Steering of the datapath. Only meaningful for the instructions that use it: an illegal or idle word changes no state,
    // so these are decoded from as few bits as possible.
    output reg  [2:0]  s_sel,       // source bus: pins, x, y, z, w, 0, isr, osr
    output wire [1:0]  a_sel,       // adder operand A
    output wire [14:0] imm,         // ORed into operand B; the source bus is 0 then
    output wire        invert,      // operand B inverted: SUB, decrement, MOV ~
    output wire [4:0]  n,           // IN / OUT bit count, 0 = 32
    output wire        t_alu, t_cfg, t_dec, t_field, t_in   // ALU, CFG read, REG--, IN or OUT, IN
);
    wire [3:0]  op = ins[31:28];
    wire [17:0] o  = ins[17:0];

    assign is_jmp    = op == 4'd0;
    assign is_wait   = op == 4'd1;
    assign is_in     = op == 4'd2;
    assign is_out    = op == 4'd3;
    assign is_push   = op == 4'd4 && !o[17];
    assign is_pull   = op == 4'd4 &&  o[17];
    assign is_mov    = op == 4'd5;
    assign is_set    = op == 4'd6;
    assign is_alu    = op == 4'd7;
    assign is_flag   = op == 4'd8;
    assign is_ldst   = op == 4'd9;
    assign is_cfg_rd = op == 4'd10 &&  o[17];
    assign is_cfg_wr = op == 4'd10 && !o[17];

    assign t_alu   = &op[2:0];
    assign t_cfg   = op[3];
    assign t_dec   = op[2:0] == 3'd0;
    assign t_field = !op[3] & !op[2];
    assign t_in    = !op[0];

    // x, y, z, w sit at 1..4 of the source bus, 5 is zero
    function [2:0] reg_src(input [1:0] r); reg_src = {&r, ^r, ~r[0]}; endfunction
    always @* casez (op)
        4'b1???: s_sel = reg_src(o[16:15]);                 // CFG write, STORE
        4'b0000,
        4'b0001: s_sel = 3'd5;                              // JMP
        4'b0010: s_sel = o[17:15];                          // IN
        4'b0011: s_sel = 3'd7;                              // OUT
        4'b0100: s_sel = 3'd1;                              // PULL on an empty FIFO copies X
        4'b0101: s_sel = o[14:12];                          // MOV
        4'b0110: s_sel = 3'd5;                              // SET
        4'b0111: s_sel = o[10] ? 3'd5 : reg_src(o[1:0]);    // ALU
    endcase

    assign a_sel  = op[0] ? o[15:14] : o[12:11];        // ALU, REG--
    assign imm    = {o[14:10] & {5{is_set}}, o[9:0] & {10{is_set | (is_alu & o[10])}}};
    assign invert = t_alu ? o[13:11] == 3'd1 : t_dec | (is_mov & o[10]);
    assign n      = op[0] ? o[13:9] : o[14:10];

    // reserved bits and values halt the engine (D15)
    wire lo10 = |o[9:0];
    reg  spr_ok, bad;
    always @* case (o[14:10])
        5'd1, 5'd13, 5'd15:                               spr_ok = 1'b1;
        5'd2, 5'd3:                                       spr_ok = o[17];
        5'd0, 5'd4, 5'd5, 5'd6, 5'd7, 5'd10, 5'd11, 5'd12,
        5'd14, 5'd19:                                     spr_ok = !o[17];
        default:                                          spr_ok = 1'b0;
    endcase
    always @* case (op)
        4'd0:    bad = o[16:11] == 6'd3 | |o[2:0];
        4'd1:    bad = o[16:11] == 6'd3 | o[16:13] == 4'b0010 | o[0];
        4'd2:    bad = lo10;
        4'd3:    bad = |o[8:0] | (o[17] & |o[16:15]);
        4'd4:    bad = lo10 | (o[17] & |o[14:10]);
        4'd5:    bad = lo10 | &o[11:10];
        4'd6:    bad = &o[17:15];
        4'd7:    bad = &o[13:11] | (!o[10] & |o[9:2]);
        4'd8:    bad = lo10 | |o[12:10] | &o[17:16];
        4'd9:    bad = |o[3:0] | &o[5:4];
        4'd10:   bad = lo10 | !spr_ok;
        default: bad = 1'b1;
    endcase
    assign illegal = bad | (!ins[27] & |ins[26:22]);
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_cond.v   (Engine: the 64 conditions)
// ====================================================================================================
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

// ====================================================================================================
// FILE: rtl/ptv_datapath.v   (Engine: registers, shifters, ALU)
// ====================================================================================================
// Datapath: source bus, bit mask, adder / logic unit and the one barrel shifter. Purely combinational.
//
//   src bus --mask--> B --invert--> mv ------------------> pins, OSR, ISR, timer, CFG registers, IN / OUT field
//                               \-> adder with A --------> ADD, SUB, REG--, AND, OR, XOR
//   osr | isr | A ------------> right shifter ------------> OSR after OUT, ISR after IN, SHL, SHR
//
// Left shifts go through the same shifter with both ends bit-reversed, which is wiring.
`default_nettype none
module ptv_datapath (
    input  wire        t_alu, t_cfg, t_dec, t_field, t_in,     // see ptv_decode
    input  wire        give_isr,        // PUSH: isr_in is the ISR unchanged
    input  wire        ld_busy,         // mem_rdata is LOAD data, not an instruction
    input  wire [1:0]  ld_size,
    input  wire [31:0] mem_rdata,
    input  wire [2:0]  s_sel,
    input  wire [1:0]  a_sel,
    input  wire        invert,
    input  wire [14:0] imm,
    input  wire [2:0]  alu_op,
    input  wire        mov_rev,         // MOV with bit reversal
    input  wire [1:0]  base_sel,        // LOAD / STORE: base register and offset
    input  wire [6:0]  offset,
    input  wire [4:0]  n,
    input  wire [31:0] x, y, z, w, isr,
    input  wire [31:0] osr,             // already bypassed from the TX FIFO when an OUT finds the OSR empty
    input  wire [15:0] pins,
    input  wire [31:0] cfg_rdata,
    output wire [31:0] src,             // raw source bus (STORE data)
    output wire [31:0] mv,              // moved / masked field
    output wire [31:0] shr,             // OSR after an OUT
    output wire [31:0] isr_in,          // ISR after an IN
    output wire [6:0]  addr,            // LOAD / STORE address
    output wire [31:0] result           // register write-back, LOAD data included
);
    genvar i;
    reg [31:0] s, a;
    always @* case (s_sel)
        3'd0: s = {16'd0, pins};
        3'd1: s = x;
        3'd2: s = y;
        3'd3: s = z;
        3'd4: s = w;
        3'd5: s = 32'd0;
        3'd6: s = isr;
        3'd7: s = osr;
    endcase
    always @* case (a_sel)
        2'd0: a = x;
        2'd1: a = y;
        2'd2: a = z;
        2'd3: a = w;
    endcase
    assign src = s;

    // low n bits set for IN and OUT (n = 0 means 32), all ones otherwise
    wire [4:0]  cnt   = n & {5{!give_isr}};
    wire        all   = !give_isr & (!t_field | n == 5'd0);
    wire [31:0] mask  = ~(32'hFFFFFFFF << cnt) | {32{all}};

    wire [31:0] b  = (s & mask) | {17'd0, imm};
    wire [31:0] bx = b ^ {32{invert}};
    wire [31:0] s_rev;
    generate for (i = 0; i < 32; i = i + 1) begin : rs assign s_rev[i] = s[31 - i]; end endgenerate
    assign mv = mov_rev ? s_rev : bx;

    wire [31:0] sum, land, lxor;
    ptv_add32 u_add (.a(a), .b(bx), .ci(invert & !t_dec), .sum(sum), .and_(land), .xor_(lxor));

    // the SRAM address must be ready early, so it has its own operand multiplexer and adder
    reg [6:0] base;
    always @* case (base_sel)
        2'd0: base = x[6:0];
        2'd1: base = y[6:0];
        2'd2: base = z[6:0];
        2'd3: base = w[6:0];
    endcase
    assign addr = base + offset;

    wire [31:0] isr_rev, a_rev;
    generate for (i = 0; i < 32; i = i + 1) begin : rv assign isr_rev[i] = isr[31 - i]; assign a_rev[i] = a[31 - i]; end endgenerate
    wire        shl_op = alu_op == 3'd5;
    wire [31:0] sh_in  = t_alu ? (shl_op ? a_rev : a) : (t_in | give_isr) ? isr_rev : osr;
    wire [4:0]  sh_n   = t_alu ? b[4:0] : cnt;
    wire [31:0] sh     = (sh_in >> sh_n) & {32{t_alu | give_isr | n != 5'd0}};
    wire [31:0] sh_rev;
    generate for (i = 0; i < 32; i = i + 1) begin : sr assign sh_rev[i] = sh[31 - i]; end endgenerate
    assign shr    = sh;
    assign isr_in = sh_rev | mv;

    // write-back: AND-OR of all results. OR is the sum of the AND and XOR terms of the adder.
    wire run    = !ld_busy;
    wire to_alu = run & t_alu;
    wire to_sum = run & (t_alu ? alu_op[2:1] == 2'b00 : t_dec & !t_cfg);
    wire to_and = to_alu & alu_op[2:1] == 2'b01;
    wire to_xor = to_alu & (alu_op == 3'd3 | alu_op == 3'd4);
    wire to_shl = to_alu & shl_op;
    wire to_shr = to_alu & alu_op[2:1] == 2'b11;
    wire to_cfg = run & t_cfg;
    wire to_mv  = run & !(t_alu | t_cfg | t_dec);               // OUT, MOV, SET
    wire [31:0] ld = {mem_rdata[31:16] & {16{ld_size == 2'd0}}, ld_size[1] ? mem_rdata[31:16] : mem_rdata[15:0]};
    assign result = (sum & {32{to_sum}}) | (land & {32{to_and}}) | (lxor & {32{to_xor}}) | (sh_rev & {32{to_shl}}) | (sh & {32{to_shr}}) |
                    (cfg_rdata & {32{to_cfg}}) | (mv & {32{to_mv}}) | (ld & {32{ld_busy}});
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_add32.v   (Engine: 32-bit adder)
// ====================================================================================================
// 32-bit adder with carry-in, Sklansky prefix tree (5 levels). The first-level terms are also the AND and XOR results of the ALU.
//
// The sum is the slowest path of the engine: SRAM, decode, operands, adder, register. An area-driven synthesis recipe turns
// any description of the tree back into a ripple of about 6 ns, so for the chip (PTV_CELLS) the carry cells are placed by
// hand: AND-OR-INVERT and OR-AND-INVERT gates in turn, an inverter only where two inputs of a node differ in polarity.
`default_nettype none
module ptv_add32 (
    input  wire [31:0] a, b,
    input  wire        ci,
    output wire [31:0] sum, and_, xor_
);
    assign and_ = a & b;
    assign xor_ = a ^ b;

    wire [31:0] g [0:5];                                // generate / propagate of the block that ends at bit i, after each level
    wire [31:0] p [0:5];
    assign g[0] = {and_[31:1], and_[0] | (ci & xor_[0])};
    assign p[0] = xor_;

    // a node is inverted once per merge it went through
    function integer merges(input integer bit_, input integer levels);
        integer k;
        begin
            merges = 0;
            for (k = 0; k < levels; k = k + 1) merges = merges + ((bit_ >> k) & 1);
        end
    endfunction

    genvar l, i;
    generate
        for (l = 0; l < 5; l = l + 1) begin : level
            for (i = 0; i < 32; i = i + 1) begin : bit_
                if ((i >> l) & 1) begin : merge
                    localparam integer J = ((i >> l) << l) - 1;             // top bit of the block below
                    localparam LOW  = merges(i, l) & 1;                     // polarity of this input, and of the block below
                    localparam FLIP = LOW != (merges(J, l) & 1);
                    ptv_carry #(.LOW(LOW), .FLIP(FLIP), .LAST(i >> (l + 1) == 0)) u (.g(g[l][i]), .p(p[l][i]), .g_low(g[l][J]), .p_low(p[l][J]),
                        .g_out(g[l+1][i]), .p_out(p[l+1][i]));
                end else begin : pass
                    assign g[l+1][i] = g[l][i];
                    assign p[l+1][i] = p[l][i];
                end
            end
        end
    endgenerate

    wire [31:0] carry;
    generate for (i = 0; i < 32; i = i + 1) begin : pol assign carry[i] = g[5][i] ^ (merges(i, 5) & 1); end endgenerate
    assign sum = xor_ ^ {carry[30:0], ci};
endmodule

// One node of the tree. LOW: g and p are active low and the outputs active high, otherwise the other way round.
// FLIP: the block below comes in the opposite polarity. LAST: the block reaches bit 0, its propagate is not needed.
module ptv_carry #(parameter LOW = 0, FLIP = 0, LAST = 0) (
    input  wire g, p, g_low, p_low,
    output wire g_out, p_out
);
    wire gl, pl;
`ifdef PTV_CELLS
    generate
        if (FLIP) begin : inv
            sg13cmos5l_inv_1 u_g (.A(g_low), .Y(gl));
            if (LAST) begin : t assign pl = 1'b0; end
            else      begin : t sg13cmos5l_inv_1 u_p (.A(p_low), .Y(pl)); end
        end else begin : same
            assign gl = g_low;
            assign pl = p_low;
        end
        if (LOW) begin : oai
            sg13cmos5l_o21ai_1 u_g (.A1(p), .A2(gl), .B1(g), .Y(g_out));
            if (LAST) begin : t assign p_out = 1'b0; end
            else      begin : t sg13cmos5l_nor2_1 u_p (.A(p), .B(pl), .Y(p_out)); end
        end else begin : aoi
            sg13cmos5l_a21oi_1 u_g (.A1(p), .A2(gl), .B1(g), .Y(g_out));
            if (LAST) begin : t assign p_out = 1'b0; end
            else      begin : t sg13cmos5l_nand2_1 u_p (.A(p), .B(pl), .Y(p_out)); end
        end
    endgenerate
`else
    assign gl = g_low ^ (FLIP != 0);
    assign pl = p_low ^ (FLIP != 0);
    assign g_out = LOW ? !((p | gl) & g) : !((p & gl) | g);
    assign p_out = LOW ? !(p | pl)       : !(p & pl);
`endif
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_tick.v   (Engine: clock divider)
// ====================================================================================================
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

// ====================================================================================================
// FILE: rtl/ptv_pins.v   (Engine: pin windows and side-set)
// ====================================================================================================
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

// ====================================================================================================
// FILE: rtl/ptv_crc.v   (Engine: CRC unit)
// ====================================================================================================
// CRC unit in the shift path, any polynomial up to 32 bits. It always shifts right, so CRC_VAL[0] is the next bit on the wire;
// MSB-first CRCs use the bit-reversed polynomial.
//
// The register works at one bit per clock. A field of n bits is XORed in at once and then shifted n times: a data bit waits,
// untouched except by the feedback it would have met anyway, until it reaches bit 0. No serialiser is needed.
`default_nettype none
module ptv_crc (
    input  wire        clk, rst_n,
    input  wire        feed,            // only when not busy
    input  wire [4:0]  n,               // 0 = 32
    input  wire [31:0] data,            // field, bits above n are 0
    input  wire        poly_we, load, preset, ones,
    input  wire [31:0] wdata,
    output wire [31:0] crc,
    output wire        busy
);
    wire [31:0] poly;
    ptv_reg #(.W(32)) u_poly (.clk(clk), .rst_n(rst_n), .en(poly_we), .d(wdata), .q(poly));

    // start value: 0, or ones over the width of the CRC (every bit at or below the top bit of the polynomial)
    wire [31:0] width;
    assign width[31] = poly[31];
    genvar i;
    generate for (i = 0; i < 31; i = i + 1) begin : w assign width[i] = poly[i] | width[i+1]; end endgenerate

    // counts ~n up to 30: one step is done in the clock of the feed itself
    reg  [4:0]  cnt;
    assign busy = cnt != 5'd30;
    wire [31:0] v    = crc ^ (data & {32{feed}});
    wire [31:0] step = {1'b0, v[31:1]} ^ (poly & {32{v[0]}});
    wire [31:0] next = load ? wdata : preset ? width & {32{ones}} : step;
    ptv_reg #(.W(32)) u_crc (.clk(clk), .rst_n(rst_n), .en(feed | busy | load | preset), .d(next), .q(crc));
    always @(posedge clk or negedge rst_n)
        if (!rst_n)    cnt <= 5'd30;
        else if (feed) cnt <= ~n;
        else if (busy) cnt <= cnt + 5'd1;
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_txq.v   (Engine: TX FIFO)
// ====================================================================================================
// TX FIFO, two words. "head" feeds an OUT that finds the OSR empty; "refill" is the word that goes into the OSR and is the
// second one when head is used in the same clock, so an OUT of a whole word can take two words at once.
// Bit reversal for MSB-first protocols is done on the way in, which keeps it out of the read path.
`default_nettype none
module ptv_txq (
    input  wire        clk, rst_n, we, reverse,
    input  wire [31:0] din,
    input  wire        pop_head, pop_refill,
    output wire [31:0] head, refill,
    output reg  [1:0]  level
);
    reg  rp;
    wire wp = rp ^ level[0];
    wire wr = we & !level[1];                       // a write to a full FIFO is dropped, never corrupts it
    wire [31:0] din_r, d, m0, m1;
    genvar i;
    generate for (i = 0; i < 32; i = i + 1) begin : rev assign din_r[i] = din[31 - i]; end endgenerate
    assign d = reverse ? din_r : din;
    ptv_reg #(.W(32)) u_m0 (.clk(clk), .rst_n(rst_n), .en(wr & !wp), .d(d), .q(m0));
    ptv_reg #(.W(32)) u_m1 (.clk(clk), .rst_n(rst_n), .en(wr &  wp), .d(d), .q(m1));
    assign head   = rp ? m1 : m0;
    assign refill = (rp ^ pop_head) ? m1 : m0;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin rp <= 1'b0; level <= 2'd0; end
        else begin
            rp    <= rp ^ pop_head ^ pop_refill;
            level <= level + {1'b0, wr} - {1'b0, pop_head} - {1'b0, pop_refill};
        end
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_rxq.v   (Engine: RX FIFO)
// ====================================================================================================
// RX FIFO, two words, each with a destination tag: [3:0] engines still to be served, [4] host still to read (D49).
// A word leaves when its tag is empty.
`default_nettype none
module ptv_rxq (
    input  wire        clk, rst_n, push,            // push only when not full
    input  wire [31:0] din,
    input  wire [4:0]  dtag,
    input  wire [3:0]  served,
    input  wire        host_pop,
    output wire [31:0] q,
    output wire [4:0]  tag,
    output reg  [1:0]  level
);
    reg        rp;
    reg  [4:0] t0, t1;
    wire       wp   = rp ^ level[0];
    wire       ne   = |level;
    wire [4:0] left = tag & ~{host_pop, served};
    wire       pop  = ne & left == 5'd0;
    wire [31:0] m0, m1;
    ptv_reg #(.W(32)) u_m0 (.clk(clk), .rst_n(rst_n), .en(push & !wp), .d(din), .q(m0));
    ptv_reg #(.W(32)) u_m1 (.clk(clk), .rst_n(rst_n), .en(push &  wp), .d(din), .q(m1));
    assign q   = rp ? m1 : m0;
    assign tag = (rp ? t1 : t0) & {5{ne}};          // an empty queue asks for nothing
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin rp <= 1'b0; level <= 2'd0; t0 <= 5'd0; t1 <= 5'd0; end
        else begin
            rp    <= rp ^ pop;
            level <= level + {1'b0, push} - {1'b0, pop};
            if (push & !wp) t0 <= dtag; else if (ne & !rp) t0 <= left;
            if (push &  wp) t1 <= dtag; else if (ne &  rp) t1 <= left;
        end
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: host/rtl/ptv_host.v   (Host block: registers, flags, interrupt)
// ====================================================================================================
// Host block: serial link, registers, flags and interrupt line. Register map: host/register-map.md.
// Few bits are stored on purpose: a flop costs 5 gates. CTRL and OWNER are write-only, STATUS clears its interrupt bits when read.
`default_nettype none
module ptv_host (
    input  wire        clk, rst_n,
    input  wire        cs, sck, mosi,       // synchronised
    output wire        miso,
    // bus
    output wire        h_word, h_push, h_pop,
    output wire [1:0]  h_eng,
    output wire [31:0] h_data,
    input  wire [31:0] rx_sel,
    input  wire [3:0]  room,
    input  wire        overrun,
    // program memory: word on the bus, one clock behind h_word
    output wire [3:0]  mem_we,
    output wire [5:0]  mem_addr,
    input  wire        mem_clash,
    // engines
    output wire [3:0]  run, pause, step, on,
    input  wire [3:0]  irq, halted, paused, rx_word,    // rx_word: tag bit 4 of the RX head
    input  wire [11:0] irq_cause,
    input  wire [27:0] pc,
    input  wire [7:0]  tx_level,
    // chip-wide
    output wire [31:0] owner,               // [2i+1:2i] engine that drives pad P(5+i), [30] filter P5-P8, [31] filter P9-P12
    input  wire [7:0]  flag_set, flag_clr,  // of all engines together
    output reg  [7:0]  flags
);
    localparam [15:0] CHIP_ID = 16'h3213;   // PTV-32, ISA 1.3
    wire        load, head, wr, sp_reg, sp_fifo, wr_mem;
    wire [7:0]  addr;
    wire [31:0] rdata;
    reg         irq_line;
    ptv_hlink u_link (.clk(clk), .rst_n(rst_n), .cs(cs), .sck(sck), .mosi(mosi), .miso(miso), .irq(irq_line), .tx_room(room), .rx_word(rx_word),
        .rdata(rdata), .load(load), .head(head), .done(h_word), .wr_mem(wr_mem), .word(h_data), .wr(wr), .sp_reg(sp_reg), .sp_fifo(sp_fifo), .addr(addr));
    assign h_eng    = addr[7:6];
    assign h_push   = wr & sp_fifo;
    assign h_pop    = load & sp_fifo;
    assign mem_addr = addr[5:0];
    assign mem_we   = {3'd0, wr_mem} << addr[7:6];

    // ------------------------------------------------------------ write
    wire [3:0] sel = 4'd1 << addr[1:0];
    wire       wreg = wr & sp_reg;
    wire [3:0] en_rx, en_tx;
    ptv_reg #(.W(20)) u_ctrl  (.clk(clk), .rst_n(rst_n), .en(wreg & sel[0]), .d({h_data[23:16], h_data[11:0]}), .q({en_tx, en_rx, on, pause, run}));
    ptv_reg #(.W(32)) u_owner (.clk(clk), .rst_n(rst_n), .en(wreg & sel[1]), .d(h_data), .q(owner));
    assign step = h_data[15:12] & {4{wreg & sel[0]}};
    wire [15:0] fw = h_data[15:0] & {16{wreg & sel[2]}};

    // ------------------------------------------------------------ read
    reg  [3:0]  pend;
    reg  [11:0] cause;
    reg         err_tx, err_mem;
    wire [31:0] pcs;
    // the top 24 bits also come back with every header: all that is needed to choose the next step
    wire [31:0] status = {rx_word, tx_level, pend, halted, cause};
    wire [31:0] info = {CHIP_ID, 6'd0, err_mem, err_tx, flags};
    genvar k;
    generate for (k = 0; k < 4; k = k + 1) begin : e
        assign pcs[8*k +: 8]    = {paused[k], pc[7*k +: 7]};
        always @(posedge clk or negedge rst_n)
            if (!rst_n)      cause[3*k +: 3] <= 3'd0;
            else if (irq[k]) cause[3*k +: 3] <= irq_cause[3*k +: 3];
    end endgenerate
    wire word_reg = sp_reg & !head;
    assign rdata = (rx_sel & {32{sp_fifo & !head}}) | (status & {32{(sp_reg & sel[0]) | head}}) | (pcs & {32{word_reg & sel[1]}}) | (info & {32{word_reg & sel[2]}});
    wire rreg = load & sp_reg;

    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin pend <= 4'd0; err_tx <= 1'b0; err_mem <= 1'b0; flags <= 8'd0; irq_line <= 1'b0; end
        else begin
            pend     <= irq | (pend & {4{!(rreg & sel[0])}});           // set beats clear, for all of these
            err_tx   <= overrun   | (err_tx  & !(rreg & sel[2]));
            err_mem  <= mem_clash | (err_mem & !(rreg & sel[2]));
            flags    <= flag_set | fw[7:0] | (flags & ~(flag_clr | fw[15:8]));
            irq_line <= |{pend, halted, err_tx, err_mem, rx_word & en_rx, room & en_tx};
        end
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: host/rtl/ptv_hlink.v   (Host block: 4-wire serial link)
// ====================================================================================================
// Serial side of the host link: CMD (8) | ADDR (16) | 32-bit words, MSB first (host/register-map.md).
//
// One shift register does both directions. In a word that reads, its first rising SCK edge loads the read data instead of
// shifting; the MOSI bit of that edge is safe in "m", which sits in front of the register. So a word can be sent and received
// in the same 32 clocks, and a word that does not read returns the previous one (echo).
// The first edge of the header loads STATUS, so every transaction starts by showing the host the state of all engines.
// The bit counter starts at 8 behind the header's 24 bits, so header and words end at the same count.
`default_nettype none
module ptv_hlink (
    input  wire        clk, rst_n,
    input  wire        cs, sck, mosi,       // behind the two synchroniser flops
    output wire        miso,                // to the pad: IRQ | READY | data
    input  wire        irq,                 // from a flop
    input  wire [3:0]  tx_room, rx_word,    // per engine: TX FIFO takes a word / a word for the host is at the RX head
    input  wire [31:0] rdata,               // read data for the word that starts in this clock
    output wire        load,                // rdata is taken in this clock, for a word that reads
    output wire        head,                // the header is coming in: rdata must be STATUS
    output reg         done,                // a word is complete in "word"
    output wire        wr_mem,              // clock after "done": write the bus register to program memory
    output wire [31:0] word,
    output wire        wr, sp_reg, sp_fifo, // command of the running transaction
    output reg  [7:0]  addr                 // [7:6] engine, [5:0] memory word, [1:0] register
);
    reg        sck_d, m, hdr;
    reg  [4:0] n;
    wire [31:0] sh;
    wire [3:0] cmd;                         // [1:0] space, [2] read, [3] write
    reg        next;                        // clock after a word: it is on the bus now; step the address
    wire rise  = sck & !sck_d & !cs;
    wire start = n == 5'd0 & !hdr;          // between two words
    assign sp_reg  = cmd[1:0] == 2'd0;
    assign sp_fifo = cmd[1:0] == 2'd1;
    assign wr   = cmd[3] & done & !hdr;
    assign wr_mem = cmd[3] & next & cmd[1:0] == 2'd2;
    assign load = rise & start & cmd[2];
    assign head = hdr;
    assign word = {sh[30:0], m};
    wire   fill = load | (hdr & n == 5'd8);
    ptv_reg #(.W(32)) u_sh  (.clk(clk), .rst_n(rst_n), .en(rise), .d(fill ? rdata : word), .q(sh));
    ptv_reg #(.W(4))  u_cmd (.clk(clk), .rst_n(rst_n), .en(done & hdr), .d(word[19:16]), .q(cmd));

    wire [1:0] e = addr[7:6];
    wire ready = !sp_fifo | ((!cmd[3] | tx_room[e]) & (!cmd[2] | rx_word[e]));
    assign miso = cs ? irq : (start & !sck) ? ready : sh[31];

    wire [5:0] low = addr[5:0] + 6'd1;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            sck_d <= 1'b0; m <= 1'b0; hdr <= 1'b1; n <= 5'd8; done <= 1'b0; next <= 1'b0; addr <= 8'd0;
        end else begin
            sck_d  <= sck;
            if (rise) m <= mosi;
            n      <= cs ? 5'd8 : n + {4'd0, rise};
            done   <= rise & (&n);
            hdr    <= cs | (hdr & !done);
            next   <= done & !hdr;
            // in FIFO space the address stays on its engine
            if (done & hdr) addr <= word[7:0];
            else if (next)  addr <= {addr[7:6] + {1'b0, (&addr[5:0]) & !sp_fifo}, low};
        end
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: host/rtl/ptv_bus.v   (The 32-bit bus between engines and host)
// ====================================================================================================
// The one 32-bit bus of the chip: words between engines (ptv_link), words from the host to TX FIFOs and program memory.
// Whatever is taken in one clock is on "bus" in the next; bus_to says which TX FIFOs write it. The same selector in front of
// it hands RX words to the host. The host needs one clock per word ("hold"), engines use all others.
`default_nettype none
module ptv_bus (
    input  wire         clk, rst_n,
    input  wire [127:0] rx_data,            // head of every RX FIFO
    input  wire [19:0]  rx_tag,
    input  wire [7:0]   tx_level,
    input  wire         h_word, h_push,     // host word complete; it goes into the TX FIFO of engine h_eng
    input  wire         h_pop,              // host takes the RX head of engine h_eng in this clock
    input  wire [1:0]   h_eng,
    input  wire [31:0]  h_data,
    output wire [31:0]  rx_sel,
    output wire [3:0]   room,
    output wire [15:0]  rx_served,          // per engine, [3:0] destinations served in this clock
    output reg  [31:0]  bus,
    output reg  [3:0]   bus_to,
    output wire         overrun             // a word meets a full TX FIFO, which drops it
);
    wire [1:0] src;
    wire [3:0] dst, full;
    wire       hold = h_word | h_pop;
    ptv_link u_link (.clk(clk), .rst_n(rst_n), .tags(rx_tag), .room(room), .hold(hold), .src(src), .go(), .dst(dst));
    genvar k;
    generate for (k = 0; k < 4; k = k + 1) begin : e
        assign full[k] = tx_level[2*k + 1];
        assign room[k] = !(full[k] | (tx_level[2*k] & bus_to[k]));       // the word under way counts
        assign rx_served[4*k +: 4] = dst & {4{src == k}};
    end endgenerate
    wire [1:0] pick = hold ? h_eng : src;
    assign rx_sel  = rx_data[32*pick +: 32];
    assign overrun = |(bus_to & full);
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin bus <= 32'd0; bus_to <= 4'd0; end
        else begin
            bus    <= h_word ? h_data : rx_sel;
            bus_to <= dst | ({3'd0, h_push} << h_eng);
        end
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_link.v   (Engine-to-engine arbiter)
// ====================================================================================================
// Engine link (D49): moves RX words to the TX FIFOs of other engines over one shared 32-bit register, one word per clock.
// The arbiter goes round robin over the engines whose head word still has an engine destination with room. All destinations that
// have room are served at once, the others stay in the tag of the word. "hold": the host uses the shared register in this clock.
`default_nettype none
module ptv_link (
    input  wire        clk, rst_n,
    input  wire [19:0] tags,            // 5 bits per engine, from ptv_rxq
    input  wire [3:0]  room,            // TX FIFO can take one more word, the one under way counted
    input  wire        hold,
    output wire [1:0]  src,
    output wire        go,
    output wire [3:0]  dst
);
    reg  [1:0] last;
    wire [3:0] ok;
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : k assign ok[g] = |(tags[5*g +: 4] & room); end endgenerate
    wire [1:0] a = last + 2'd1, b = last + 2'd2, c = last + 2'd3;
    assign src = ok[a] ? a : ok[b] ? b : ok[c] ? c : last;
    assign go  = !hold & |ok;
    assign dst = go ? tags[5*src +: 4] & room : 4'd0;
    always @(posedge clk or negedge rst_n)
        if (!rst_n)  last <= 2'd0;
        else if (go) last <= src;
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: host/rtl/ptv_mempair.v   (Program memory ports, borrowing)
// ====================================================================================================
// Program memories of a pair of engines (0-1 or 2-3). A stopped engine lends its memory: the other sees it as words 64-127 (D51).
// The owner of a memory is chosen by its run bit, a flop, so the late next address of one engine never steers the other's memory.
// Stopped: the host writes, otherwise the neighbour has the port. The host wins; "clash" reports whoever was hit.
`default_nettype none
module ptv_mempair (
    input  wire        clk, rst_n,
    input  wire [1:0]  run, halted,         // a halted engine uses no memory: what address its last, illegal word computed is no clash
    input  wire [13:0] addr,                // per engine: [6] neighbour's memory
    input  wire [3:0]  we,
    input  wire [63:0] wdata,
    output wire [63:0] rdata,
    input  wire [1:0]  h_we,
    input  wire [5:0]  h_addr,
    input  wire [31:0] h_data,
    output wire        clash,
    // two 64 x 32 single-port memories
    output wire [11:0] s_addr,
    output wire [3:0]  s_we,
    output wire [63:0] s_wdata,
    input  wire [63:0] s_rdata
);
    reg  [1:0] far, h_was;                  // last access of the engine was to the neighbour; the host wrote in the last clock
    wire [1:0] bad;
    genvar m;
    generate for (m = 0; m < 2; m = m + 1) begin : k
        localparam N = 1 - m;
        assign s_addr[6*m +: 6]   = run[m] ? addr[7*m +: 6]   : h_we[m] ? h_addr : addr[7*N +: 6];
        assign s_wdata[32*m +: 32] = run[m] ? wdata[32*m +: 32] : h_we[m] ? h_data : wdata[32*N +: 32];
        assign s_we[2*m +: 2]     = run[m] ? we[2*m +: 2] & {2{!addr[7*m + 6]}} : {2{h_we[m]}} | (we[2*N +: 2] & {2{addr[7*N + 6]}});
        assign rdata[32*m +: 32]  = far[m] ? s_rdata[32*N +: 32] : s_rdata[32*m +: 32];
        assign bad[m] = (h_was[m] & (run[m] | far[N])) | (far[m] & run[N] & !halted[m]);
    end endgenerate
    assign clash = |bad;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin far <= 2'd0; h_was <= 2'd0; end
        else begin far <= {addr[13], addr[6]}; h_was <= h_we; end
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: host/rtl/ptv_pads.v   (Pad synchronisers, spike filter, ownership)
// ====================================================================================================
// Pad side of the chip: input synchronisers, spike filter on uio, owner and open-drain selection.
// The pin latches of the engines are the output flops (D65): behind them only static selection.
// Filter: a level is taken over after 4 equal clocks, so spikes up to 50 ns vanish (I2C fast mode); it adds 4 clocks of delay.
`default_nettype none
module ptv_pads (
    input  wire        clk, rst_n,
    input  wire [7:0]  ui_in, uio_in,
    output wire [7:0]  uo_out, uio_out, uio_oe,
    input  wire        miso,
    input  wire [31:0] owner,
    input  wire [63:0] val, od,             // 16 per engine: {P23, P19..P5}
    input  wire [31:0] dir,                 // 8 per engine: P12..P5
    output wire [23:0] pads                 // what engines and host block see
);
    wire [14:0] out;
    reg  [23:0] s1, s2;
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin s1 <= 24'h400000; s2 <= 24'h400000; end       // chip select high
        else begin s1 <= {miso, ui_in[7:5], out[14:8], uio_in, ui_in[4:0]}; s2 <= s1; end
    genvar p;
    generate
        for (p = 0; p < 15; p = p + 1) begin : o
            wire [1:0] w = owner[2*p +: 2];
            wire       v = val[{w, 4'd0} + p], d = od[{w, 4'd0} + p];
            assign out[p] = v & !d;
            if (p < 8) begin : b
                assign uio_out[p] = out[p];
                assign uio_oe[p]  = d ? !v : dir[{w, 3'd0} + p];
            end
        end
        for (p = 0; p < 8; p = p + 1) begin : f
            reg [1:0] n;
            reg       q;
            wire      x = s2[5 + p] ^ q;
            always @(posedge clk or negedge rst_n)
                if (!rst_n) begin n <= 2'd0; q <= 1'b0; end
                else begin n <= x ? n + 2'd1 : 2'd0; q <= q ^ (x & (&n)); end
            assign pads[5 + p] = owner[30 + p/4] ? q : s2[5 + p];
        end
    endgenerate
    assign uo_out = {miso, out[14:8]};
    assign pads[4:0]   = s2[4:0];
    assign pads[23:13] = s2[23:13];
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: rtl/ptv_reg.v   (Register with enable (clock gated on the chip))
// ====================================================================================================
// Register with write enable and asynchronous reset.
// With PTV_ICG the enable goes to a clock-gate cell instead of one hold multiplexer per bit; used for ASIC builds only.
`default_nettype none
module ptv_reg #(parameter W = 32, parameter [W-1:0] RST = {W{1'b0}}) (
    input  wire         clk, rst_n, en,
    input  wire [W-1:0] d,
    output reg  [W-1:0] q
);
`ifdef PTV_ICG
    localparam GATE = W >= 4;           // below that a gate is larger than the multiplexers
`else
    localparam GATE = 0;
`endif
    generate
        if (GATE) begin : gated
            wire gclk;
            ptv_clkgate u_cg (.clk(clk), .en(en), .gclk(gclk));
            always @(posedge gclk or negedge rst_n)
                if (!rst_n) q <= RST;
                else        q <= d;
        end else begin : held
            always @(posedge clk or negedge rst_n)
                if (!rst_n)  q <= RST;
                else if (en) q <= d;
        end
    endgenerate
endmodule

// Clock gate: library cell on the chip, latch model elsewhere.
module ptv_clkgate (input wire clk, en, output wire gclk);
`ifdef PTV_ICG
`ifdef SIM
    reg open;
    always @* if (!clk) open = en;
    assign gclk = clk & open;
`else
    (* keep *) sg13cmos5l_lgcp_1 u_cell (.CLK(clk), .GATE(en), .GCLK(gclk));
`endif
`else
    assign gclk = clk & en;             // not used in this configuration
`endif
endmodule
`default_nettype wire

// ====================================================================================================
// FILE: memory   (64 x 16 bits, one port, synchronous: same ports and behaviour as IHP's SRAM macro)
// ====================================================================================================
// Read: address in one clock, data after the next edge. Write: the read port keeps its last value. Contents are not reset;
// engines stay stopped until the host has loaded them.
`default_nettype none
`ifdef PTV_SRAM_MACRO
(* blackbox *)
module RM_IHPSG13_1P_64x16_c2 (
    input  wire        A_CLK, A_MEN, A_WEN, A_REN,
    input  wire [5:0]  A_ADDR,
    input  wire [15:0] A_DIN,
    input  wire        A_DLY,
    output wire [15:0] A_DOUT
);
endmodule
`else
module RM_IHPSG13_1P_64x16_c2 (
    input  wire        A_CLK,
    input  wire        A_MEN,       // memory enable
    input  wire        A_WEN,       // write enable
    input  wire        A_REN,       // read enable
    input  wire [5:0]  A_ADDR,
    input  wire [15:0] A_DIN,
    input  wire        A_DLY,       // timing setting of the real macro, no function here
    output reg  [15:0] A_DOUT
);
    reg [15:0] mem [0:63];
    always @(posedge A_CLK)
        if (A_MEN) begin
            if (A_WEN) mem[A_ADDR] <= A_DIN;
            if (A_REN) A_DOUT <= mem[A_ADDR];
        end
    wire _unused = A_DLY;
endmodule
`endif
`default_nettype wire
