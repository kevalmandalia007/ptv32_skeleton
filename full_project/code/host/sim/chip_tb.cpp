#include "Vchip_tb.h"
#include "verilated.h"
#include "Vchip_tb___024root.h"
extern "C" {
void* tb_new() { auto t = new Vchip_tb; t->rst_n = 0; t->ui_in = 0x80; t->uio_in = 0; t->clk = 0; t->eval(); for (int k = 0; k < 3; k++) { t->clk = 1; t->eval(); t->clk = 0; t->eval(); } t->rst_n = 1; t->eval(); return t; }
unsigned tb_mem(void* h, unsigned e, unsigned a) { auto r = ((Vchip_tb*)h)->rootp; return e == 0 ? r->chip_tb__DOT__s__BRA__0__KET____DOT__mem[a] : e == 1 ? r->chip_tb__DOT__s__BRA__1__KET____DOT__mem[a] : e == 2 ? r->chip_tb__DOT__s__BRA__2__KET____DOT__mem[a] : r->chip_tb__DOT__s__BRA__3__KET____DOT__mem[a]; }
void tb_time(void* h, unsigned long long t) { ((Vchip_tb*)h)->rootp->chip_tb__DOT__core__DOT__tb = t; }
void tb_del(void* h) { delete (Vchip_tb*)h; }
void tb_step(void* h, unsigned ui, unsigned uio, unsigned* o) { auto t = (Vchip_tb*)h; t->ui_in = ui; t->uio_in = uio; t->clk = 1; t->eval(); t->clk = 0; t->eval(); o[0] = t->uo_out; o[1] = t->uio_out; o[2] = t->uio_oe; o[3] = t->run; }
}
