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
