#include "Vtop.h"
#include "Vtop___024root.h"
#include "verilated.h"
#include <cstdint>
double sc_time_stamp() { return 0; }
#define M(n) t->rootp->tt_um_kevalmandalia007_ptv32__DOT__##n##__DOT__mem_mem_0_0_s__DOT__m[a]
static void word(Vtop* t, int k, int a, SData*& l, SData*& h) { switch (k) { case 0: l=&M(sram_e0_lo); h=&M(sram_e0_hi); break; case 1: l=&M(sram_e1_lo); h=&M(sram_e1_hi); break; case 2: l=&M(sram_e2_lo); h=&M(sram_e2_hi); break; default: l=&M(sram_e3_lo); h=&M(sram_e3_hi); } }
static void tick(Vtop* t) { t->clk = 1; t->eval(); t->clk = 0; t->eval(); }
extern "C" {
void c_wr(Vtop* t, int k, int a, uint32_t v) { SData *l, *h; word(t, k, a, l, h); *l = v; *h = v >> 16; }
uint32_t c_rd(Vtop* t, int k, int a) { SData *l, *h; word(t, k, a, l, h); return *l | (uint32_t)*h << 16; }
Vtop* c_new() { auto* t = new Vtop; t->ena = 1; t->rst_n = 1; t->clk = 0; t->ui_in = 0x80; t->uio_in = 0; t->eval(); for (int i = 0; i < 4; i++) tick(t); t->rst_n = 0; t->eval(); for (int k = 0; k < 4; k++) for (int a = 0; a < 64; a++) c_wr(t, k, a, 0xF0000BAD); for (int k = 0; k < 3; k++) tick(t); t->rst_n = 1; t->eval(); return t; }
void c_del(Vtop* t) { delete t; }
void c_step(Vtop* t, uint32_t ui, uint32_t uio, uint32_t r, uint32_t* o) { t->ui_in = ui; t->uio_in = uio; t->rst_n = r; tick(t); o[0] = t->uo_out; o[1] = t->uio_out; o[2] = t->uio_oe; }
}
