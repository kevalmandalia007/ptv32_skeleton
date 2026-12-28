#include "Vhost_tb.h"
#include "verilated.h"
extern "C" {
void* tb_new() { auto t = new Vhost_tb; t->rst_n = 0; t->cs = 1; t->clk = 0; t->eval(); t->clk = 1; t->eval(); t->clk = 0; t->rst_n = 1; t->eval(); return t; }
void tb_del(void* h) { delete (Vhost_tb*)h; }
// i: inputs of this clock; o: outputs seen in this clock (before the edge)
void tb_step(void* h, const unsigned* i, unsigned* o) {
    auto t = (Vhost_tb*)h; t->cs = i[0] & 1; t->sck = i[0] >> 1 & 1; t->mosi = i[0] >> 2 & 1; t->push = i[1]; t->eat = i[2]; t->din0 = i[3]; t->din1 = i[4]; t->din2 = i[5]; t->din3 = i[6]; t->dtag = i[7];
    t->irq = i[8]; t->halted = i[9]; t->paused = i[10]; t->cause = i[11]; t->pc = i[12]; t->clash = i[13]; t->fset = i[14]; t->fclr = i[15];
    t->eval();
    unsigned r[] = {t->miso, t->run, t->pause, t->step, t->on, t->mem_we, t->mem_addr, t->owner, t->bus, t->flags, t->txl, t->rxl, t->tags, t->tx0, t->tx1, t->tx2, t->tx3}; for (int k = 0; k < 17; k++) o[k] = r[k];
    t->clk = 1; t->eval(); t->clk = 0; t->eval(); }
}
