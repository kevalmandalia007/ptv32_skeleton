# HLD and pin-architecture amendments from the frozen ISA (PTV-32 v1.2, 24 Dec 2026; v1.1 20 Dec; v1.0 19 Dec)

The ISA freeze (isa_final/05_FINAL_ISA_SPEC.md) changes these points of `design/high-level-architecture.md` and `design/pin-architecture.md`. Apply them when those documents are next edited; until then this list overrides them.

| # | Frozen text said | Now | Source |
|---|---|---|---|
| A1 | pin windows address a 32-entry pin space | 24-entry pin space, windows wrap mod 24 (a window of up to 16 pins can straddle P23/P0); the old wording contradicted the 16-pin hard rule across P23 | D16, isa-inputs C1 |
| A2 | separate JMP-pin base | none: `pinN` conditions index the IN window | D19 |
| A3 | side-set value pins | 5 role-mapped controls: value of a pin, direction of a pin, or direction of the whole OUT window | D03, isa-inputs C4 |
| A4 | per-register shift direction | OUT shifts right, IN shifts left; REV_PULL / REV_PUSH bit-reverse words at the FIFO boundary | D41 |
| A5 | (no rule) | each engine's pin latch (value + direction) is host-writable while stopped and reaches the pad as soon as ownership is set | D36 |
| A6 | (no rule) | an output-only pad (uo_out) reads back its driven value; an input-only pad ignores writes | isa-inputs C3 |
| A7 | owner mux on every pin | owner/output mux only on the 16 drivable pads (uio[7:0], uo_out[7:0]); uo_out[7] also selects the host MISO/IRQ source | isa-inputs C2 |
| A8 | engine core 34k µm² | ~53k µm² per engine (synthesised datapath, IHP slow corner, pre-layout); chip logic ~408k µm² after A11 (was ~440k), just above the 75% gate; decide after the skeleton hardening run, with pre-approved savings FIFO depth 2 and RX FIFO 16-bit ("one CRC" withdrawn, A12) | 04 s4, 06 s6 |
| A9 | special registers (draft list) | D42 map as reduced by D45: engines read TIMER, TB_LO/HI, CRC_VAL, STATUS; SPR 4-9 and 16-18 reserved | D42, D45 |
| A10 | (no rule) | pin effects happen at instruction issue; autopull refills eagerly | D37, D40 |
| A11 | helper pool 2 CRC + 1 line coder + 2 matchers; time base with 4 captures + 2 compares | helper pool = 2 CRC units; time base = 48-bit counter only (read by engines via TB_LO/HI); event sources 3-7 reserved. No tier-1 program in either role needs the removed blocks; they cost 32.2k µm² / ~1.9k cells | D45 |
| A12 | pre-approved saving "one CRC (-6k)" | withdrawn: a CAN node (TX + RX) and a 1553 node each need both CRC units at once | D46 |
| A13 | (no rule) | engine enable: first instruction on clock 4; edge history loaded with the current synchronised levels; event latches cleared | D44 |
| A14 | engines exchange only the 8 shared flags; RX FIFO goes to the host only | an RX word carries a destination tag (engines 0-3, host); a round-robin link moves one word per clock over the host data register into the TX FIFOs; 5-bit default route per engine in host configuration (reset = host); host write to a full TX FIFO is dropped and flagged | D49, design/engine-router.md |
| A15 | FIFOs 4 x 32 | 2 x 32, TX and RX | D50 |
| A16 | a stopped neighbour's SRAM can be borrowed | confirmed as the only way to run more than 64 words: fixed pairs 0-1 and 2-3, the lender stays stopped, max 128 words; the SRAM owner is chosen by the registered run bit. Two running engines never share an SRAM | D51, design/shared-sram-option.md |
| A17 | area gate 75 %, decide after the skeleton run (A8) | done: the stand-in passes gds + precheck at 55 % logic utilisation, and the build passes at 71 % (FILL 28, 65.2 MHz). The limit is horizontal wiring; follow "Rules for the real RTL" | D52, hardening/02_routing_study.md |
| A18 | host commands READ_MEM and READ_CFG, UART-host mode, time base readable by the host | left out; replaced by the echo, small programs and a host copy | D68, D69, host/register-map.md |
| A19 | per pad: owner + enable, filter 0/2/4/16, inversion, 1-flop input | owner only; one 4-clock filter on uio, enabled per nibble | D69, D70 |
| A20 | IRQ masks per cause | program IRQ, halt and errors always on; RX and TX conditions maskable per engine | host/register-map.md |
| A21 | reads at most 11 MHz | 15 MHz with late sampling; READY between words; state in every header; TX and RX word in one transfer | D67 |
