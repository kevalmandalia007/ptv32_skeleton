// C interface to the real top level for chip/sim/lock.py: pads in, pads out, plus a look at the engines' state.
#include "Vtop.h"
#include "Vtop___024root.h"
#include "verilated.h"
#include <cstdint>
double sc_time_stamp() { return 0; }
#define P tt_um_kevalmandalia007_ptv32__DOT__
#define CAT_(a, b) a##b
#define CAT(a, b) CAT_(a, b)
#define TOP(x) t->rootp->CAT(P, x)
#define R(k, x) TOP(core__DOT__e__BRA__##k##__KET____DOT__u__DOT__##x)
#define STATE(k) case k: { int i = 0; \
    s[i++] = R(k, pc); s[i++] = R(k, x); s[i++] = R(k, y); s[i++] = R(k, z); s[i++] = R(k, w); s[i++] = R(k, osr); s[i++] = R(k, isr); s[i++] = R(k, osr_cnt); s[i++] = R(k, isr_cnt); \
    s[i++] = R(k, timer); s[i++] = R(k, timer_zero); s[i++] = R(k, delay) + R(k, second); s[i++] = R(k, waiting); s[i++] = R(k, pend); s[i++] = R(k, halted); s[i++] = R(k, ev_a); s[i++] = R(k, ev_b); \
    s[i++] = R(k, underflow); s[i++] = R(k, overflow); s[i++] = R(k, tx_level); s[i++] = R(k, rx_level); s[i++] = R(k, rx_data); s[i++] = R(k, rx_tag); s[i++] = R(k, pin_val); s[i++] = R(k, pin_dir); \
    s[i++] = R(k, pin_od); s[i++] = R(k, crc); s[i++] = R(k, crc_busy); s[i++] = R(k, u_tick__DOT__div); s[i++] = R(k, u_tick__DOT__left); s[i++] = R(k, ld_busy); s[i++] = R(k, ld_reg); \
    s[i++] = R(k, tx_head); s[i++] = R(k, win); s[i++] = R(k, mode); s[i++] = R(k, wrap); s[i++] = R(k, thr); s[i++] = R(k, eva_cfg); s[i++] = R(k, evb_cfg); s[i++] = R(k, crc_on); s[i++] = R(k, paused); break; }
#define MEM(k) case k: lo = &TOP(sram_e##k##_lo__DOT__mem)[a]; hi = &TOP(sram_e##k##_hi__DOT__mem)[a]; break;
static void word(Vtop* t, int k, int a, SData*& lo, SData*& hi) { switch (k) { MEM(0) MEM(1) MEM(2) MEM(3) } }
static void tick(Vtop* t) { t->clk = 1; t->eval(); t->clk = 0; t->eval(); }
#define RESETQ TOP(core__DOT__u_host__DOT__u_ctrl__DOT__q)
extern "C" {
void c_wr(Vtop* t, int k, int a, uint32_t v) { SData *l = 0, *h = 0; word(t, k, a, l, h); *l = v & 0xFFFF; *h = v >> 16; }
uint32_t c_rd(Vtop* t, int k, int a) { SData *l = 0, *h = 0; word(t, k, a, l, h); return *l | (uint32_t)*h << 16; }
// Power-up: the reset chain starts at 1, as silicon may do. (All zeros would hide the falling edge of the engines' reset, which an event simulator needs.)
Vtop* c_new() { auto* t = new Vtop; t->ena = 1; t->rst_n = 1; t->clk = 0; t->ui_in = 0x80; t->uio_in = 0; t->eval(); TOP(core__DOT__rs) = 3; RESETQ = 0xFFFFF; t->eval(); t->rst_n = 0; t->eval(); for (int k = 0; k < 4; k++) for (int a = 0; a < 64; a++) c_wr(t, k, a, 0xF0000BAD);
    for (int k = 0; k < 3; k++) tick(t); t->rst_n = 1; t->eval(); return t; }
void c_del(Vtop* t) { delete t; }
void c_time(Vtop* t, uint64_t v) { TOP(core__DOT__tb) = v; }
void c_step(Vtop* t, uint32_t ui, uint32_t uio, uint32_t rst_n, uint32_t* o) { t->ui_in = ui; t->uio_in = uio; t->rst_n = rst_n; tick(t);
    o[0] = t->uo_out; o[1] = t->uio_out; o[2] = t->uio_oe; o[3] = TOP(core__DOT__pads); o[4] = TOP(core__DOT__flags); o[5] = TOP(core__DOT__run); o[6] = TOP(core__DOT__u_host__DOT__err_mem); o[7] = (uint32_t)TOP(core__DOT__tb); o[8] = TOP(core__DOT__tb) >> 32; }
void c_state(Vtop* t, int k, uint32_t* s) { switch (k) { STATE(0) STATE(1) STATE(2) STATE(3) } }
}
