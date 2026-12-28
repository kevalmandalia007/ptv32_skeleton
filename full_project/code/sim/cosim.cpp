// C interface to the Verilated engine for sim/cosim.py
#include "Vengine_tb.h"
#include "Vengine_tb___024root.h"
#include "verilated.h"
#include <cstdint>
#define R(x) t->rootp->engine_tb__DOT__dut__DOT__##x
double sc_time_stamp() { return 0; }
extern "C" {
Vengine_tb* eng_new() {
    auto* t = new Vengine_tb; t->rst_n = 0; t->clk = 0; t->run = 0; t->pause = 0; t->step = 0; t->tx_we = 0; t->rx_host_pop = 0; t->rx_served = 0; t->pads = 0; t->flags = 0; t->timebase = 0;
    t->eval(); t->clk = 1; t->eval(); t->clk = 0; t->rst_n = 1; t->eval(); return t;
}
void eng_del(Vengine_tb* t) { delete t; }
void eng_mem(Vengine_tb* t, int a, uint32_t v) { t->rootp->engine_tb__DOT__mem[a] = v; }
uint32_t eng_memr(Vengine_tb* t, int a) { return t->rootp->engine_tb__DOT__mem[a]; }
void eng_run(Vengine_tb* t, int run) { t->run = run & 1; t->pause = run >> 1 & 1; t->step = run >> 2 & 1; }
// in: pads, flags, tb_lo, tb_hi, tx_we, tx_data, served, host_pop.  out: outputs of this clock before the edge (flag_set, flag_clr, irq, cause)
void eng_step(Vengine_tb* t, const uint32_t* in, uint32_t* out) {
    t->pads = in[0]; t->flags = in[1]; t->timebase = in[2] | (uint64_t)in[3] << 32; t->tx_we = in[4]; t->tx_data = in[5]; t->rx_served = in[6]; t->rx_host_pop = in[7];
    t->eval(); out[0] = t->flag_set; out[1] = t->flag_clr; out[2] = t->irq; out[3] = t->irq_cause;
    t->clk = 1; t->eval(); t->clk = 0; t->eval();
}
void eng_state(Vengine_tb* t, uint32_t* s) {
    int i = 0;
    s[i++] = t->pc; s[i++] = R(x); s[i++] = R(y); s[i++] = R(z); s[i++] = R(w); s[i++] = R(osr); s[i++] = R(isr); s[i++] = R(osr_cnt); s[i++] = R(isr_cnt);
    s[i++] = R(timer); s[i++] = R(timer_zero); s[i++] = R(delay) + R(second); s[i++] = R(waiting); s[i++] = R(pend); s[i++] = t->halted; s[i++] = R(ev_a); s[i++] = R(ev_b);
    s[i++] = R(underflow); s[i++] = R(overflow); s[i++] = t->tx_level; s[i++] = t->rx_level; s[i++] = t->rx_data; s[i++] = t->rx_tag; s[i++] = t->pin_val; s[i++] = t->pin_dir;
    s[i++] = t->pin_od; s[i++] = R(crc); s[i++] = R(crc_busy); s[i++] = R(u_tick__DOT__div); s[i++] = R(u_tick__DOT__left); s[i++] = R(ld_busy); s[i++] = R(ld_reg);
    s[i++] = R(tx_head); s[i++] = R(win); s[i++] = R(mode); s[i++] = R(wrap); s[i++] = R(thr); s[i++] = R(eva_cfg); s[i++] = R(evb_cfg); s[i++] = R(crc_on); s[i++] = t->paused;
}
}
