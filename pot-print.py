# pot-print.py  -  Day 1 extension  ·  d1-06-pot-to-led without the LED
# =============================================================================
# WHAT IT DOES
#   Reads the potentiometer and prints its value a few times per second:
#   the raw ADC reading, the voltage on the wiper, and the knob position as a
#   percentage. Turn the knob and watch the numbers move.
#   Stop it with Ctrl-C in the REPL, or the MicroPico stop button.
#
# WIRING - a potentiometer is a divider you can turn
#   One outer leg --- 3.3 V
#   Other outer leg --- GND
#   Middle leg (wiper) --- GPIO9
#
#   Reverse the two outer legs and the knob works backwards. Nothing breaks.
#
# PIN CONFIGURATION
POT_PIN = 9            # must be GPIO1-GPIO10 (ADC1); workshop: pot on GPIO9
PRINT_EVERY_MS = 200   # how often a line is printed
# =============================================================================

from machine import Pin, ADC
import time

pot = ADC(Pin(POT_PIN))
pot.atten(ADC.ATTN_11DB)

print("Turn the knob. Ctrl-C to stop.")
print("raw      volts    percent")

try:
    while True:
        raw = pot.read_u16()
        # read_uv() uses the chip's factory calibration, so it is closer to a
        # multimeter than raw / 65535 * 3.3 would be.
        volts = pot.read_uv() / 1000000
        percent = raw / 65535 * 100

        print("{:<8} {:<8.2f} {:.0f}".format(raw, volts, percent))
        time.sleep_ms(PRINT_EVERY_MS)

except KeyboardInterrupt:
    print("stopped")
