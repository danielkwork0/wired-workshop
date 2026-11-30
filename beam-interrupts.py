# beam-interrupts.py  -  Day 2 extension  ·  the beam-break, on interrupts (as on the board)
# =============================================================================
# THE STATE
#
#       beam_state = 1   broken
#       beam_state = 0   intact
#
#   on_beam_broken   rising edge  (0 -> 1)   beam_state = 1
#   on_beam_back     falling edge (1 -> 0)   beam_state = 0
#
#   The handlers only record WHAT happened and WHEN. The main loop notices
#   beam_state changed and does the printing.
#
# ONE PIN, ONE HANDLER
#   MicroPython keeps a single irq handler per pin: a second pin.irq(...) call
#   replaces the first. So we register one handler on BOTH edges and let it
#   read the pin to decide which of the two functions to call.
#
# WIRING - same as d2-05-beam-break.py
#   Receiver (3-wire):  3.3 V --- red     GND --- black     OUT (white) --- GPIO15
#   Emitter  (2-wire):  3.3 V --- red     GND --- black
#
# PIN CONFIGURATION
BEAM_PIN = 15
# =============================================================================

from machine import Pin
import time

event_ms = None
beam_state = 0


def on_beam_back(p):
    global event_ms, beam_state
    event_ms = time.ticks_ms()
    beam_state = 0


def on_beam_broken(p):
    global event_ms, beam_state
    event_ms = time.ticks_ms()
    beam_state = 1


def on_edge(p):
    if p.value():
        on_beam_broken(p)
    else:
        on_beam_back(p)


pin = Pin(BEAM_PIN, Pin.IN, Pin.PULL_UP)
beam_state = pin.value()
pin.irq(trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING, handler=on_edge)

last_ms = None
last_state = beam_state

print("Beam-break interrupts on GPIO{}. Wave a hand through the beam. Ctrl-C to stop."
      .format(BEAM_PIN))

try:
    while True:
        if last_state != beam_state:
            print(f"beam changed {beam_state}")
            if last_ms is not None:
                print(f"time between events {time.ticks_diff(event_ms, last_ms)}")
            last_ms = event_ms
            last_state = beam_state

except KeyboardInterrupt:
    print("stopped")
finally:
    pin.irq(handler=None)
