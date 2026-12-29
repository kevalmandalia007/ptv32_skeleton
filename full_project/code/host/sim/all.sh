#!/bin/bash
# all.sh [SECONDS]: every test of the host block (about 12 min)
cd "$(dirname "$(readlink -f "$0")")"; S=${1:-60}; [ -f ../../sim/build/libengine.so ] || ../../sim/build.sh; ./build.sh host && ./build.sh chip || exit 1
echo "== lock-step with the model"; pypy3 lockstep.py $RANDOM $S & pypy3 lockstep.py $((RANDOM + 40000)) $S; wait
echo "== UART over four wires"; pypy3 first.py
echo "== host functions"; pypy3 features.py
echo "== protocols, whole chip, 15 MHz link"; pypy3 protocols.py > /tmp/prot_all.txt & J=200 T=5 pypy3 protocols.py uart:X spi:X i2c ws2812 jtag swd canfd usb_ls i3c > /tmp/prot_slow.txt; wait; cat /tmp/prot_all.txt; echo "== 12 MHz, host with pauses"; cat /tmp/prot_slow.txt
