"""Full-duplex UART on ONE engine: constant-time polling loop (18 Dec 2026).

Every loop iteration ("slot") is exactly L = 10 engine ticks on every path:
RX half 5 ticks + TX half 5 ticks. One bit = N slots (N-times oversampling).
Bit period = N * L * divider clocks.

Registers: X = TX events left (0 = idle)  Z = TX phase
           Y = RX samples left (0 = idle) W = RX phase
Config:    OUT/SET base = TX pin, IN base = JMP pin = RX pin,
           autopush at 9 bits (8 data + stop), NON-BLOCKING (drop + flag),
           shift right (LSB first), wrap = whole program.
TX word from the host: (byte << 1) | (1 << 9)  -> start, 8 data, stop.
RX word to the host: ISR after 9 shifts; byte = (word >> 23) & 0xFF,
           stop bit = word >> 31 (framing check on the host).
"""

PROG = """
top:     jmp !y, rx_idle          ; RX idle?
         jmp w--, rx_wait         ; not yet at the sample point
         in pins, 1               ; sample (autopush after 9)
         set w, N-1
         jmp y--, tx              ; always taken here; counts samples
rx_wait: jmp tx [2]
rx_hi:   jmp tx [2]
rx_idle: jmp pin, rx_hi           ; line high: stay idle
         set w, W0                ; start edge seen: first sample at mid bit 0
         set y, 9 [1]             ; falls through into tx
tx:      jmp !x, tx_idle          ; TX idle?
         jmp z--, tx_wait
         out pins, 1              ; next bit (start, d0..d7, stop)
         set z, N-1
         jmp x--, top             ; always taken here; counts events
tx_wait: jmp top [2]
tx_idle: jmp txne, tx_load
         jmp top [2]
tx_load: pull noblock             ; never empty here
         set x, 10 [1]            ; wrap -> top
"""
