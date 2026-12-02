# led-pulse.py  -  LED on/off with a set ON time and OFF time
# =============================================================================
# WHAT IT DOES
#   Turns the LED on for ON_MS, then off for OFF_MS, forever.
#   Default: 1 ms on, 3 ms off
#       period     = ON_MS + OFF_MS        = 4 ms
#       frequency  = 1 / period            = 250 Hz
#       duty cycle = ON_MS / period        = 1/4 = 25 %
#   At 250 Hz your eye cannot see the blinking: the LED just looks dimmer
#   (about a quarter brightness). Set OFF_MS = 3000 to see slow 1 ms flashes.
#   Stop it with Ctrl-C in the REPL, or the MicroPico stop button.
#
# WIRING - LED + resistor in series
#   GPIO5 --- resistor (220-330 ohm) --- LED long leg (+, anode)
#   LED short leg (-, cathode) --- GND
#
# PIN CONFIGURATION
LED_PIN = 5     # output pin
ON_MS   = 100    # time LED is ON  (milliseconds)
OFF_MS  = 3000     # time LED is OFF (milliseconds)
# =============================================================================

from machine import Pin
import time

led = Pin(LED_PIN, Pin.OUT)

period_ms = ON_MS + OFF_MS
print("ON  {} ms, OFF {} ms".format(ON_MS, OFF_MS))
print("period {} ms, frequency {:.2f} Hz, duty cycle {:.1f} %".format(
    period_ms, 1000 / period_ms, 100 * ON_MS / period_ms))
print("Ctrl-C to stop.")

# Timing uses ticks_us deadlines instead of plain sleep_ms(), so the small
# time spent running the loop itself does not add up and stretch the period.
on_us = ON_MS * 1000
off_us = OFF_MS * 1000

try:
    t = time.ticks_us()
    while True:
        led.value(1)
        t = time.ticks_add(t, on_us)
        while time.ticks_diff(t, time.ticks_us()) > 0:
            pass

        led.value(0)
        t = time.ticks_add(t, off_us)
        while time.ticks_diff(t, time.ticks_us()) > 0:
            pass
except KeyboardInterrupt:
    pass
finally:
    led.value(0)   # leave the LED off when stopped
    print("Stopped.")
