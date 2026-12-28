# SPDX-License-Identifier: Apache-2.0
"""PTV-32 on the pins of the Tiny Tapeout module, RTL or gate-level netlist.

A simulated RP2350 (verif/host/sim/rp2350.py) uses nothing but the four host wires at 15 MHz: it loads programs, starts engines and moves data. On
every clock the 24 output bits are compared with the whole-chip simulator (verif/chip/sim/chipsim.py), a Python model written from the specification.
On the other side of the protocol pins sit independent models of the partner devices.
    make | make GATES=yes          PTV_TESTS="uart,at_once" picks tests"""
import os, random, sys, types
import cocotb
from cocotb.task import bridge, resume
from cocotb.triggers import FallingEdge, RisingEdge, Timer
V = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verif"); sys.path[:0] = [os.path.join(V, d) for d in ("isa", "sim", "host/sim", "chip/sim")]
import lock, lockhost, rp2350, features, first, multi
from chipsim import Undefined
PICK = os.environ.get("PTV_TESTS", "").split(","); DUT = None

async def reset():
    d = DUT; d.ena.value = 1; d.clk.value = 0; d.ui_in.value = 0x80; d.uio_in.value = 0; d.rst_n.value = 0
    for _ in range(3): await cycle()
    d.rst_n.value = 1; await Timer(1, "ns")
async def cycle(): d = DUT; await Timer(8, "ns"); d.clk.value = 1; await Timer(8, "ns"); d.clk.value = 0; await Timer(1, "ns")
async def clock(ui, uio): d = DUT; d.ui_in.value = ui; d.uio_in.value = uio; await cycle(); return int(d.uo_out.value), int(d.uio_out.value), int(d.uio_oe.value)

class Pins:
    """the chip behind its pins, for the comparison in lock.Both. int() of an output fails if any bit is unknown."""
    deep = False
    def __init__(s, *_): resume(reset)(); s.L = s; s.h = None; s.run = 0
    def clock(s, ui, uio, rst_n=1): s.o = (*resume(clock)(ui, uio), 0, 0, 0); return s.o
class Chip:
    """interface of rp2350.Rtl"""
    def __init__(s, *_): s.both = lock.Both(rtl=Pins()); s.t = 0; s.o = [0, 0, 0, 0]; s.L = s; s.h = None; s.live = True
    def tb_mem(s, h, k, a): return s.both.sim.mem[k][a]              # the memories cannot be read from outside; the outputs showed that they agree
    def tb_time(s, h, t): pass
    def clock(s, link, ui=0, uio=0):
        s.t += 1; cs, sck, mosi = link.pads(s.t); ui = ui & 31 | mosi << 5 | sck << 6 | cs << 7
        if s.live:
            try: s.both.clock(ui, uio)
            except Undefined: s.live = False                          # a test broke a rule on purpose (long_program_and_clash): the chip goes on alone
        else: s.both.rtl.clock(ui, uio)
        o = s.both.rtl.o; s.o = [*o[:3], s.both.sim.run]; link.miso(s.t, o[0] >> 7); return s.o
for m in (rp2350, features, first, lockhost.protocols): m.Rtl = Chip
lockhost.Chip = Chip

def fill():
    """random bits in the memories, as after power-up. Only where a test makes an engine fetch words that nobody loaded; everywhere else they stay unknown,
    so that any use of a word that was not loaded shows up as an unknown output"""
    r = random.Random(1)
    for k in range(4):
        for h in ("lo", "hi"):
            m = getattr(DUT.user_project, f"sram_e{k}_{h}").i_SRAM_1P_behavioral.memory
            for a in range(64): m[a].value = r.getrandbits(16)
def case(name):
    def deco(f):
        async def t(dut):
            global DUT
            DUT = dut; fill() if name == "long_program_and_clash" else None; r = await bridge(f)(); dut._log.info(f"{name}: {r or 'ok'}")
        t.__name__ = t.__qualname__ = name; skip = PICK != [""] and name not in PICK; t = cocotb.test(skip=skip)(t); globals()[name] = t; return f
    return deco
for n in ("identify_and_reset_state", "reset_releases_pads", "dump_memory_by_neighbour", "pause_and_step", "start_on_the_same_clock", "interrupt_causes", "illegal_word_interrupts",
          "long_program_and_clash", "reload_one_while_others_run", "flags_and_time_base", "dropped_word", "spike_filter"): case(n)(features.T[n])
@case("uart")
def _():
    """first contact: identify, load a full-duplex UART, loop 14 characters back"""
    r, t = first.main(); assert r[0] == b"Hello, PTV-32!" and not r[2]["dropped"], r; return r[0]
@case("uart_i2c_spi_leds_at_once")
def _(): multi.Bench.baud = 460800; return multi.S["the_three_required"]()
@case("two_long_programs")
def _(): return multi.S["two_long_programs"]()
@case("ethernet_usb_uart_at_once")
def _(): multi.Bench.baud = 460800; return multi.S["stretch_goals"]()
