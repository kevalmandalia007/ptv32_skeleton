"""Joins the 19 frozen design files into one Verilog file.   usage (in the unpacked tree, see chip/README.md):  python3 make_single_file.py OUT_SYNTH.v [OUT_READING.v]
OUT_SYNTH: synthesisable anywhere, with a plain 64 x 16 memory. OUT_READING: the same files with IHP's empty SRAM shell (needs the repository tree, SHELL_V = path of sram_bb.v)."""
import os, sys
F = [("chip/rtl/project.v", "Top level: Tiny Tapeout pins, core, eight SRAM macros"), ("host/rtl/ptv_core.v", "Wiring of the chip: engines, bus, host, memories, pads"), ("rtl/ptv_engine.v", "One engine (four identical copies on the chip)"),
     ("rtl/ptv_decode.v", "Engine: instruction decoder"), ("rtl/ptv_cond.v", "Engine: the 64 conditions"), ("rtl/ptv_datapath.v", "Engine: registers, shifters, ALU"), ("rtl/ptv_add32.v", "Engine: 32-bit adder"), ("rtl/ptv_tick.v", "Engine: clock divider"),
     ("rtl/ptv_pins.v", "Engine: pin windows and side-set"), ("rtl/ptv_crc.v", "Engine: CRC unit"), ("rtl/ptv_txq.v", "Engine: TX FIFO"), ("rtl/ptv_rxq.v", "Engine: RX FIFO"), ("host/rtl/ptv_host.v", "Host block: registers, flags, interrupt"), ("host/rtl/ptv_hlink.v", "Host block: 4-wire serial link"),
     ("host/rtl/ptv_bus.v", "The 32-bit bus between engines and host"), ("rtl/ptv_link.v", "Engine-to-engine arbiter"), ("host/rtl/ptv_mempair.v", "Program memory ports, borrowing"), ("host/rtl/ptv_pads.v", "Pad synchronisers, spike filter, ownership"), ("rtl/ptv_reg.v", "Register with enable (clock gated on the chip)")]
HEAD = '''// ================================================================================================================================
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
// CONTENTS (line: file)'''
MEMORY = '''// ====================================================================================================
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
'''
RHEAD = '''// PTV-32 protocol emulator: the whole chip in one file, for reading. Frozen 28 Dec 2026 (D80).
// Joined from the 19 frozen source files, unchanged, in reading order: top level first. The project uses the separate files.
//
// Contents (line: file)'''
BAR = "// " + "=" * 100
part = lambda f, d, t: [BAR, f"// FILE: {f}   ({d})", BAR] + t.rstrip("\n").split("\n") + [""]
body = [part(f, d, open(f).read()) for f, d in F]
def write(out, head, last, width=0):
    al = [l for b in body for l in b] + last; fi = [(i, l[9:]) for i, l in enumerate(al) if l.startswith("// FILE: ")]; n = len(head) + len(fi) + 1; txt = "\n".join(head + [f"//   {n + i:5d}: {l}" for i, l in fi] + [""] + al); open(out, "w").write(txt); print(out, txt.count("\n") + 1, "lines")
write(sys.argv[1], HEAD.split("\n"), MEMORY.split("\n"))
if len(sys.argv) > 2: write(sys.argv[2], RHEAD.split("\n"), part("src/sram_bb.v", "Empty shell of the IHP SRAM macro; the real one comes from the PDK", open(os.environ.get("SHELL_V", "/home/claude/repo_final/src/sram_bb.v")).read()))
