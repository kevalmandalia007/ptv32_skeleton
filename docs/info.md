## How it works

Skeleton of the PTV-32 protocol emulator for the first hardening run: four engines (registers, shift
registers, timer, divider, FIFOs and the real condition/next-PC and datapath logic), eight IHP
RM_IHPSG13_1P_64x16_c2 SRAM macros (2 per engine), an SPI host link, pad synchronisers, the pin-owner
mux, the 48-bit time base, two CRC units and eight flags. It has the size and the critical paths of the
real design; it is not functional.

## How to test

Not meant to be tested: this run measures area, routability, timing at 60 MHz, SRAM power hookup and
precheck. The functional RTL replaces `ptv_engine_skel.v` and the host link.

## External hardware

None.
