# Tests of PTV-32

[cocotb](https://docs.cocotb.org/en/stable/) tests on the pins of the Tiny Tapeout module. A simulated RP2350 on the four host wires loads programs and
moves data; the outputs are compared on every clock with a simulator of the whole chip (`../verif/chip/sim/chipsim.py`); independent models sit on the
protocol pins.

```sh
pip install -r requirements.txt
make                                            # RTL, about 5 minutes
make PTV_TESTS="uart,uart_i2c_spi_leds_at_once" # some tests
make GATES=yes                                  # netlist: copy it to gate_level_netlist.v first, PDK_ROOT must be set (Icarus 13)
make PLUSARGS=+dump PTV_TESTS=uart              # waveforms in tb.fst
```
