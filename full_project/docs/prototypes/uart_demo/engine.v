// One programmable bit engine (UART subset of ISA v0). Sketch, not tape-out ready.
module engine #(parameter AW = 5) (
  input  wire          clk, rst_n,
  input  wire          tick,          // clock-divider enable
  output wire [AW-1:0] pc_o,          // program-memory read address
  input  wire [15:0]   instr,         // program-memory read data
  // configuration (written by the loader)
  input  wire [1:0]    side_cfg,      // 0 none, 1 = 1 bit, 2 = 1 bit optional
  input  wire [2:0]    out_base, side_base, in_base,
  input  wire [AW-1:0] wrap_top, wrap_bottom,
  // pins
  input  wire [7:0]    pins_in,
  output reg  [7:0]    pins_out,
  // FIFOs to/from host
  input  wire          txf_valid,
  input  wire [31:0]   txf_data,
  output wire          txf_pop,
  output wire          rxf_push,
  output wire [31:0]   rxf_data
);
  reg [AW-1:0] pc;  reg [15:0] x;  reg [31:0] osr, isr;  reg [4:0] delay;
  assign pc_o = pc;

  // ---- decode
  wire [2:0] op = instr[15:13];
  wire [4:0] f  = instr[12:8];
  wire [7:0] a  = instr[7:0];
  wire [4:0] n  = a[4:0];                       // bit count (1..8 in this sketch)
  reg side_en, side_val;  reg [4:0] dly;
  always @* case (side_cfg)                      // side-set and delay share 5 bits
    2'd0:    begin side_en = 1'b0; side_val = 1'b0; dly = f;                end
    2'd1:    begin side_en = 1'b1; side_val = f[4]; dly = {1'b0, f[3:0]};   end
    default: begin side_en = f[4]; side_val = f[3]; dly = {2'b00, f[2:0]};  end
  endcase

  // ---- conditions
  wire in_delay  = (delay != 5'd0);
  wire wait_pin  = pins_in[(in_base + a[2:0]) & 3'd7];
  wire stall     = (op == 3'd1 && wait_pin != a[7]) ||      // WAIT not satisfied
                   (op == 3'd4 && a[7] && !txf_valid);       // PULL on empty FIFO
  wire jmp_taken = (op == 3'd0) && (a[7:5] == 3'd0 || (a[7:5] == 3'd1 && x != 16'd0));
  wire [AW-1:0] pc_next = jmp_taken ? a[AW-1:0] :
                          (pc == wrap_top) ? wrap_bottom : pc + 1'b1;
  wire fire = rst_n && tick && !in_delay && !stall;  // completes this cycle (never in reset)

  wire [7:0]  pins_rot = (pins_in >> in_base) | (pins_in << (4'd8 - in_base));
  wire [31:0] in_bits  = {24'd0, pins_rot} & ((32'd1 << n) - 32'd1);

  assign txf_pop  = fire && op == 3'd4 &&  a[7];
  assign rxf_push = fire && op == 3'd4 && !a[7];
  assign rxf_data = isr;

  integer i;
  always @(posedge clk) begin
    if (!rst_n) begin                           // flops don't power up at 0
      pc <= 0; x <= 0; osr <= 0; isr <= 0; delay <= 0; pins_out <= 8'hFF;
    end else if (tick) begin
      if (in_delay) delay <= delay - 5'd1;
      else begin
        if (side_en) pins_out[side_base] <= side_val;   // applies even when stalled
        if (!stall) begin
          case (op)
            3'd0: if (a[7:5] == 3'd1) x <= x - 16'd1;                    // JMP X--
            3'd2: isr <= (isr >> n) | (in_bits << (6'd32 - n));         // IN pins, n
            3'd3: begin                                                  // OUT pins, n
                    osr <= osr >> n;
                    for (i = 0; i < 8; i = i + 1)
                      if (i < n) pins_out[(out_base + i) & 7] <= osr[i];
                  end
            3'd4: if (a[7]) osr <= txf_data; else isr <= 32'd0;          // PULL / PUSH
            3'd7: case (a[7:5])                                          // SET
                    3'd0: pins_out[out_base] <= a[0];
                    3'd1: x <= {11'd0, a[4:0]};
                    default: ;
                  endcase
            default: ;
          endcase
          pc    <= pc_next;
          delay <= dly;
        end
      end
    end
  end
endmodule
