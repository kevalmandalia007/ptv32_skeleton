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
