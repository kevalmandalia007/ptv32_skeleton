/*
 * PTV-32 protocol emulator: SKELETON for the first hardening run (20 Dec 2026).
 * Real floorplan content: 4 engines (state + measured combinational paths), 8 IHP SRAM macros
 * (2 per engine = 64 x 32, a stopped neighbour's pair lends 64 more words), SPI host link,
 * 2-flop pad synchronisers, pin-owner mux on the 16 drivable pads, 48-bit time base, 2 CRC units,
 * 8 flags. NOT functional RTL: decode and host protocol are simplified. Purpose: area, routability,
 * 60 MHz timing of SRAM DOUT -> next PC -> SRAM ADDR, SRAM power hookup, precheck.
 * Host frame (48 bits, MSB first, CS low): [47:44] cmd, [43:42] engine, [41:32] addr, [31:0] data.
 */
`default_nettype none
module tt_um_ptv32_skeleton #(parameter FILL = 7, TXA = 1, RXA = 1) (
    input  wire [7:0] ui_in, output wire [7:0] uo_out,
    input  wire [7:0] uio_in, output wire [7:0] uio_out, output wire [7:0] uio_oe,
    input  wire ena, input wire clk, input wire rst_n);

  // ---------------- pads (P0-P4 ui_in[4:0], P5-P12 uio, P13-P19 uo_out[6:0], P20-P22 ui_in[7:5], P23 uo_out[7])
  wire [23:0] pad_out_val;  // what the owner mux drives (uo_out read back)
  wire [23:0] pad_raw = {pad_out_val[23], ui_in[7:5], pad_out_val[19:13], uio_in, ui_in[4:0]};
  reg  [23:0] sync1, sync2;
  always @(posedge clk) begin sync1 <= pad_raw; sync2 <= sync1; end

  // ---------------- SPI host link (CS = P20, SCK = P21, MOSI = P22, MISO/IRQ = P23)
  wire cs = sync2[20], sck = sync2[21], mosi = sync2[22];
  reg sck_d; reg [47:0] sh; reg [5:0] nbit; reg [31:0] miso_sh;
  reg [3:0] cmd; reg [1:0] heng; reg [9:0] haddr; reg [31:0] hdata; reg hstrobe;
  always @(posedge clk) begin
    sck_d <= sck; hstrobe <= 1'b0;
    if (!rst_n || cs) begin nbit <= 0; end
    else if (sck && !sck_d) begin
      sh <= {sh[46:0], mosi}; nbit <= nbit + 1; miso_sh <= {miso_sh[30:0], 1'b0};
      if (nbit == 6'd47) begin {cmd, heng, haddr, hdata} <= {sh[46:0], mosi}; hstrobe <= 1'b1; nbit <= 0; end
    end
    if (hstrobe && cmd == 4'd3) miso_sh <= rword;
    // engine link: a routed word borrows the host data register, so the chip keeps ONE 32-bit broadcast bus
    rdst_q <= rst_n ? rdst : 4'd0;
    if (rgo) hdata <= rword;
  end
  wire host_load = !cs && sck && !sck_d && nbit == 6'd47, host_rd = hstrobe && cmd == 4'd3;
  wire [19:0] tags; wire [3:0] room, rdst; reg [3:0] rdst_q; wire [1:0] rsrc; wire rgo;
  wire [31:0] rword = rxq[host_rd ? heng : rsrc];
  ptv_link u_link(.clk(clk), .rst_n(rst_n), .tags(tags), .room(room), .hold(host_load | host_rd), .src(rsrc), .go(rgo), .dst(rdst));
  genvar q; generate for (q = 0; q < 4; q = q + 1) begin : lv assign room[q] = (txl[q] + {2'd0, rdst_q[q]}) < (3'd1 << TXA); end endgenerate
  reg [3:0] run; reg [47:0] owner;  // 2 bits per pad: owner engine
  reg [23:0] od, own_en; reg [1:0] irq_src_sel;

  // ---------------- engines + SRAM
  wire [31:0] ins [0:3]; wire [6:0] faddr [0:3]; wire ldst [0:3]; wire st [0:3]; wire [6:0] la [0:3]; wire [31:0] sd [0:3];
  wire [23:0] pv [0:3]; wire [23:0] pd [0:3]; wire [31:0] rxq [0:3]; wire [2:0] txl [0:3]; wire [2:0] rxl [0:3];
  wire [7:0] fs [0:3]; wire [7:0] fc [0:3]; wire irqe [0:3]; wire crcb [0:3]; wire crce [0:3];
  wire [15:0] dout_lo [0:3]; wire [15:0] dout_hi [0:3];
  reg [47:0] tb; reg [7:0] flags; reg [31:0] crc [0:1]; reg [31:0] poly [0:1]; reg [4:0] cw [0:1]; reg [1:0] catt [0:1];
  wire [31:0] crcv0 = crc[0], crcv1 = crc[1];

  // address / data seen by each macro pair m (pair m belongs to engine m; engine m^1 may borrow it when m is stopped)
  wire [5:0] maddr [0:3]; wire mwe [0:3]; wire [31:0] mdin [0:3];
  genvar m;
  generate for (m = 0; m < 4; m = m + 1) begin : pairs
    wire host_wr = hstrobe && cmd == 4'd0 && heng == m;
    localparam integer nb = m ^ 1;
    // The address source is chosen by the REGISTERED run bit, not by the freshly computed next PC (that put the next-PC
    // logic in front of the SRAM write enable, 25 Dec). A stopped engine's own fetch is not needed: see run_e below.
    wire borrow = !run[m];
    wire [6:0] own_a = ldst[m] ? la[m] : faddr[m];
    wire [6:0] nb_a  = ldst[nb] ? la[nb] : faddr[nb];
    assign maddr[m] = host_wr ? haddr[5:0] : (borrow ? nb_a[5:0] : own_a[5:0]);
    assign mwe[m]   = host_wr | (borrow ? (ldst[nb] & st[nb] & la[nb][6]) : (ldst[m] & st[m] & !la[m][6]));
    assign mdin[m]  = host_wr ? hdata : (borrow ? sd[nb] : sd[m]);
  end endgenerate

  RM_IHPSG13_1P_64x16_c2 sram_e0_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[0]), .A_REN(!mwe[0]), .A_ADDR(maddr[0]), .A_DIN(mdin[0][15:0]),  .A_DLY(1'b1), .A_DOUT(dout_lo[0]));
  RM_IHPSG13_1P_64x16_c2 sram_e0_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[0]), .A_REN(!mwe[0]), .A_ADDR(maddr[0]), .A_DIN(mdin[0][31:16]), .A_DLY(1'b1), .A_DOUT(dout_hi[0]));
  RM_IHPSG13_1P_64x16_c2 sram_e1_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[1]), .A_REN(!mwe[1]), .A_ADDR(maddr[1]), .A_DIN(mdin[1][15:0]),  .A_DLY(1'b1), .A_DOUT(dout_lo[1]));
  RM_IHPSG13_1P_64x16_c2 sram_e1_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[1]), .A_REN(!mwe[1]), .A_ADDR(maddr[1]), .A_DIN(mdin[1][31:16]), .A_DLY(1'b1), .A_DOUT(dout_hi[1]));
  RM_IHPSG13_1P_64x16_c2 sram_e2_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[2]), .A_REN(!mwe[2]), .A_ADDR(maddr[2]), .A_DIN(mdin[2][15:0]),  .A_DLY(1'b1), .A_DOUT(dout_lo[2]));
  RM_IHPSG13_1P_64x16_c2 sram_e2_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[2]), .A_REN(!mwe[2]), .A_ADDR(maddr[2]), .A_DIN(mdin[2][31:16]), .A_DLY(1'b1), .A_DOUT(dout_hi[2]));
  RM_IHPSG13_1P_64x16_c2 sram_e3_lo (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[3]), .A_REN(!mwe[3]), .A_ADDR(maddr[3]), .A_DIN(mdin[3][15:0]),  .A_DLY(1'b1), .A_DOUT(dout_lo[3]));
  RM_IHPSG13_1P_64x16_c2 sram_e3_hi (.A_CLK(clk), .A_MEN(1'b1), .A_WEN(mwe[3]), .A_REN(!mwe[3]), .A_ADDR(maddr[3]), .A_DIN(mdin[3][31:16]), .A_DLY(1'b1), .A_DOUT(dout_hi[3]));

  genvar e;
  generate for (e = 0; e < 4; e = e + 1) begin : eng
    localparam integer nb = e ^ 1;
    wire [31:0] own_w = {dout_hi[e], dout_lo[e]}, nb_w = {dout_hi[nb], dout_lo[nb]};
    reg run_q; always @(posedge clk) run_q <= rst_n & run[e];
    wire run_e = run[e] & run_q;  // one clock after start: the first word has been fetched from the engine's own address
    reg pc6;  // which pair the fetched word came from (registered with the fetch address)
    always @(posedge clk) pc6 <= ldst[e] ? la[e][6] : faddr[e][6];
    assign ins[e] = pc6 ? nb_w : own_w;
    ptv_engine_skel #(.TXA(TXA), .RXA(RXA)) u (
      .clk(clk), .rst_n(rst_n), .run(run_e), .ins(ins[e]), .fetch_addr(faddr[e]),
      .ldst(ldst[e]), .st(st[e]), .ldst_addr(la[e]), .st_data(sd[e]), .ld_data(ins[e]),
      .pads(sync2), .pin_val(pv[e]), .pin_dir(pd[e]),
      .cfg_we(hstrobe && cmd == 4'd1 && heng == e), .cfg_a(haddr[3:0]), .cfg_d(hdata),
      .tx_we((hstrobe && cmd == 4'd2 && heng == e) | rdst_q[e]), .tx_d(hdata), .rx_re(host_rd && heng == e), .rx_q(rxq[e]),
      .rx_tag(tags[5*e +: 5]), .rx_served(rsrc == e ? rdst : 4'd0),
      .tx_lvl(txl[e]), .rx_lvl(rxl[e]), .tb(tb), .flags(flags), .flag_set(fs[e]), .flag_clr(fc[e]), .irq(irqe[e]),
      .crc_val(catt[0] == e ? crcv0 : crcv1), .crc_bit(crcb[e]), .crc_en(crce[e]));
  end endgenerate

  // ---------------- chip-wide state: host config, time base, flags, CRC units, IRQ
  integer i;
  always @(posedge clk) begin
    if (!rst_n) begin run <= 0; tb <= 0; flags <= 0; own_en <= 0; end
    else begin
      tb <= tb + 1;
      flags <= (flags | fs[0] | fs[1] | fs[2] | fs[3]) & ~(fc[0] | fc[1] | fc[2] | fc[3]);
      if (hstrobe) case (cmd)
        4'd4: run <= hdata[3:0];
        4'd5: owner <= {hdata[15:0], owner[47:16]};
        4'd6: {od, own_en} <= {hdata[23:0], hdata[23:0] ^ {owner[23:0]}};
        4'd7: begin poly[haddr[0]] <= hdata; end
        4'd8: begin crc[haddr[0]] <= hdata; cw[haddr[0]] <= haddr[5:1]; catt[haddr[0]] <= heng; end
        default: ;
      endcase
      for (i = 0; i < 2; i = i + 1)
        if (crce[catt[i]]) crc[i] <= {crc[i][30:0], 1'b0} ^ ((crc[i][cw[i]] ^ crcb[catt[i]]) ? poly[i] : 32'd0);
    end
  end

  // ---------------- pin-owner mux: only the 16 drivable pads (uio P5-P12, uo_out P13-P19, P23)
  genvar p;
  generate for (p = 5; p < 24; p = p + 1) begin : own
    if (p <= 19 || p == 23) begin : drv
      wire [1:0] o = owner[2 * p +: 2];
      wire v = pv[o][p], d = pd[o][p] & own_en[p];
      assign pad_out_val[p] = od[p] ? 1'b0 : v;
      if (p <= 12) begin : uio
        assign uio_out[p - 5] = od[p] ? 1'b0 : v;
        assign uio_oe[p - 5]  = od[p] ? (d & !v) : d;
      end
    end else begin : nodrv
      assign pad_out_val[p] = 1'b0;
    end
  end endgenerate
  assign pad_out_val[4:0] = 5'd0;
  wire irq_any = irqe[0] | irqe[1] | irqe[2] | irqe[3];
  assign uo_out[6:0] = pad_out_val[19:13] ^ {6'd0, ^fill_out};
  assign uo_out[7] = cs ? (own_en[23] ? pad_out_val[23] : irq_any) : miso_sh[31];

  // ---------------- optional filler: FILL lanes of 32-bit LFSR + adder (about 5.5k um2 each) to bracket the
  // area estimate (measured, IHP slow lib: FILL = 0 -> 367.5k um2 / 25.2k cells; each lane +5.5k; FILL = 7 -> ~406k = v1.1 estimate)
  wire [31:0] fill_out;
  ptv_filler #(.N(FILL)) u_fill(.clk(clk), .seed(tb[31:0] ^ ins[0]), .q(fill_out));
  wire _unused = &{fill_out, ena, txl[0], txl[1], txl[2], txl[3], rxl[0], rxl[1], rxl[2], rxl[3], pd[0][4:0], 1'b0};
endmodule
