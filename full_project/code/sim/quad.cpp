// C interface to the four-engine model for sim/quad.py
#include "Vquad_tb.h"
#include "Vquad_tb___024root.h"
#include "verilated.h"
#include <cstdint>
double sc_time_stamp() { return 0; }
#define E(k, x) t->rootp->quad_tb__DOT__e__BRA__##k##__KET____DOT__##x
template <int K> void state(Vquad_tb* t, uint32_t* s);
#undef R
#define R(x) E(0, dut__DOT__##x)
template <> void state<0>(Vquad_tb* t, uint32_t* s) {
    int i = 0;
    s[i++] = R(pc); s[i++] = R(x); s[i++] = R(y); s[i++] = R(z); s[i++] = R(w); s[i++] = R(osr); s[i++] = R(isr); s[i++] = R(osr_cnt); s[i++] = R(isr_cnt);
    s[i++] = R(timer); s[i++] = R(timer_zero); s[i++] = R(delay) + R(second); s[i++] = R(waiting); s[i++] = R(pend); s[i++] = R(halted); s[i++] = R(ev_a); s[i++] = R(ev_b);
    s[i++] = R(underflow); s[i++] = R(overflow); s[i++] = R(tx_level); s[i++] = R(rx_level); s[i++] = R(rx_data); s[i++] = R(rx_tag); s[i++] = R(pin_val); s[i++] = R(pin_dir);
    s[i++] = R(pin_od); s[i++] = R(crc); s[i++] = R(crc_busy); s[i++] = R(u_tick__DOT__div); s[i++] = R(u_tick__DOT__left); s[i++] = R(ld_busy); s[i++] = R(ld_reg);
    s[i++] = R(tx_head); s[i++] = R(win); s[i++] = R(mode); s[i++] = R(wrap); s[i++] = R(thr); s[i++] = R(eva_cfg); s[i++] = R(evb_cfg); s[i++] = R(crc_on); s[i++] = R(paused);
}
#undef R
#define R(x) E(1, dut__DOT__##x)
template <> void state<1>(Vquad_tb* t, uint32_t* s) {
    int i = 0;
    s[i++] = R(pc); s[i++] = R(x); s[i++] = R(y); s[i++] = R(z); s[i++] = R(w); s[i++] = R(osr); s[i++] = R(isr); s[i++] = R(osr_cnt); s[i++] = R(isr_cnt);
    s[i++] = R(timer); s[i++] = R(timer_zero); s[i++] = R(delay) + R(second); s[i++] = R(waiting); s[i++] = R(pend); s[i++] = R(halted); s[i++] = R(ev_a); s[i++] = R(ev_b);
    s[i++] = R(underflow); s[i++] = R(overflow); s[i++] = R(tx_level); s[i++] = R(rx_level); s[i++] = R(rx_data); s[i++] = R(rx_tag); s[i++] = R(pin_val); s[i++] = R(pin_dir);
    s[i++] = R(pin_od); s[i++] = R(crc); s[i++] = R(crc_busy); s[i++] = R(u_tick__DOT__div); s[i++] = R(u_tick__DOT__left); s[i++] = R(ld_busy); s[i++] = R(ld_reg);
    s[i++] = R(tx_head); s[i++] = R(win); s[i++] = R(mode); s[i++] = R(wrap); s[i++] = R(thr); s[i++] = R(eva_cfg); s[i++] = R(evb_cfg); s[i++] = R(crc_on); s[i++] = R(paused);
}
#undef R
#define R(x) E(2, dut__DOT__##x)
template <> void state<2>(Vquad_tb* t, uint32_t* s) {
    int i = 0;
    s[i++] = R(pc); s[i++] = R(x); s[i++] = R(y); s[i++] = R(z); s[i++] = R(w); s[i++] = R(osr); s[i++] = R(isr); s[i++] = R(osr_cnt); s[i++] = R(isr_cnt);
    s[i++] = R(timer); s[i++] = R(timer_zero); s[i++] = R(delay) + R(second); s[i++] = R(waiting); s[i++] = R(pend); s[i++] = R(halted); s[i++] = R(ev_a); s[i++] = R(ev_b);
    s[i++] = R(underflow); s[i++] = R(overflow); s[i++] = R(tx_level); s[i++] = R(rx_level); s[i++] = R(rx_data); s[i++] = R(rx_tag); s[i++] = R(pin_val); s[i++] = R(pin_dir);
    s[i++] = R(pin_od); s[i++] = R(crc); s[i++] = R(crc_busy); s[i++] = R(u_tick__DOT__div); s[i++] = R(u_tick__DOT__left); s[i++] = R(ld_busy); s[i++] = R(ld_reg);
    s[i++] = R(tx_head); s[i++] = R(win); s[i++] = R(mode); s[i++] = R(wrap); s[i++] = R(thr); s[i++] = R(eva_cfg); s[i++] = R(evb_cfg); s[i++] = R(crc_on); s[i++] = R(paused);
}
#undef R
#define R(x) E(3, dut__DOT__##x)
template <> void state<3>(Vquad_tb* t, uint32_t* s) {
    int i = 0;
    s[i++] = R(pc); s[i++] = R(x); s[i++] = R(y); s[i++] = R(z); s[i++] = R(w); s[i++] = R(osr); s[i++] = R(isr); s[i++] = R(osr_cnt); s[i++] = R(isr_cnt);
    s[i++] = R(timer); s[i++] = R(timer_zero); s[i++] = R(delay) + R(second); s[i++] = R(waiting); s[i++] = R(pend); s[i++] = R(halted); s[i++] = R(ev_a); s[i++] = R(ev_b);
    s[i++] = R(underflow); s[i++] = R(overflow); s[i++] = R(tx_level); s[i++] = R(rx_level); s[i++] = R(rx_data); s[i++] = R(rx_tag); s[i++] = R(pin_val); s[i++] = R(pin_dir);
    s[i++] = R(pin_od); s[i++] = R(crc); s[i++] = R(crc_busy); s[i++] = R(u_tick__DOT__div); s[i++] = R(u_tick__DOT__left); s[i++] = R(ld_busy); s[i++] = R(ld_reg);
    s[i++] = R(tx_head); s[i++] = R(win); s[i++] = R(mode); s[i++] = R(wrap); s[i++] = R(thr); s[i++] = R(eva_cfg); s[i++] = R(evb_cfg); s[i++] = R(crc_on); s[i++] = R(paused);
}
extern "C" {
Vquad_tb* q_new() { auto* t = new Vquad_tb; t->rst_n = 0; t->clk = 0; t->run = 0; t->tx_we = 0; t->host_pop = 0; t->pads = 0; t->timebase = 0; t->owned = 0; t->owner = 0;
    t->eval(); t->clk = 1; t->eval(); t->clk = 0; t->rst_n = 1; t->eval(); return t; }
void q_del(Vquad_tb* t) { delete t; }
void q_mem(Vquad_tb* t, int k, int a, uint32_t v) { switch (k) { case 0: E(0, mem)[a] = v; break; case 1: E(1, mem)[a] = v; break; case 2: E(2, mem)[a] = v; break; default: E(3, mem)[a] = v; } }
uint32_t q_memr(Vquad_tb* t, int k, int a) { switch (k) { case 0: return E(0, mem)[a]; case 1: return E(1, mem)[a]; case 2: return E(2, mem)[a]; default: return E(3, mem)[a]; } }
void q_own(Vquad_tb* t, uint32_t mask, uint32_t lo, uint32_t hi) { t->owned = mask; t->owner = lo | (uint64_t)hi << 32; }
// in: run, tx_we, host_pop, tx0..3, pads, tb_lo, tb_hi    out: pad value and enable flops before the edge, irq, cause
void q_step(Vquad_tb* t, const uint32_t* in, uint32_t* out) {
    t->run = in[0]; t->tx_we = in[1]; t->host_pop = in[2]; t->tx0 = in[3]; t->tx1 = in[4]; t->tx2 = in[5]; t->tx3 = in[6]; t->pads = in[7]; t->timebase = in[8] | (uint64_t)in[9] << 32;
    t->eval(); out[0] = t->irq; out[1] = t->cause; t->clk = 1; t->eval(); t->clk = 0; t->eval(); out[2] = t->out; out[3] = t->oe; out[4] = t->rootp->quad_tb__DOT__flags;
}
void q_state(Vquad_tb* t, int k, uint32_t* s) { switch (k) { case 0: state<0>(t, s); break; case 1: state<1>(t, s); break; case 2: state<2>(t, s); break; default: state<3>(t, s); } }
}
