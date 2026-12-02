# pot-to-led.py  -  potentiometer sets LED brightness (ADC -> PWM)
# =============================================================================
# WHAT IT DOES
#   Reads the potentiometer with the ADC (analog to digital converter) and
#   uses that number as the PWM duty cycle of the LED:
#       knob at one end   -> duty   0 %  -> LED off
#       knob in middle    -> duty  50 %  -> LED half on
#       knob at other end -> duty 100 %  -> LED fully on
#   Same idea as led-pulse.py (on time / off time), but the hardware PWM does
#   the switching and the knob chooses the duty cycle.
#   Prints the reading a few times per second.
#   Stop it with Ctrl-C in the REPL, or the MicroPico stop button.
#
# WIRING
#   Potentiometer:
#     One outer leg --- 3.3 V
#     Other outer leg --- GND
#     Middle leg (wiper) --- GPIO8
#   LED + resistor in series:
#     GPIO5 --- resistor (220-330 ohm) --- LED long leg (+, anode)
#     LED short leg (-, cathode) --- GND
#
# PIN CONFIGURATION
POT_PIN = 8            # analog input  (must be GPIO1-GPIO10, ADC1)
LED_PIN = 5            # PWM output
PWM_FREQ = 1000        # Hz; fast enough that the LED does not flicker
PRINT_EVERY_MS = 200   # how often a line is printed
# =============================================================================

from machine import Pin, ADC, PWM
import time

pot = ADC(Pin(POT_PIN))
pot.atten(ADC.ATTN_11DB)          # full 0-3.3 V input range

led = PWM(Pin(LED_PIN), freq=PWM_FREQ)

print("Turn the knob. Ctrl-C to stop.")
print("raw      volts    duty %")

last_print = time.ticks_ms()

try:
    while True:
        raw = pot.read_u16()      # 0 ... 65535
        led.duty_u16(raw)         # same 0 ... 65535 scale, so pass it straight on

        if time.ticks_diff(time.ticks_ms(), last_print) >= PRINT_EVERY_MS:
            last_print = time.ticks_ms()
            volts = pot.read_uv() / 1000000
            print("{:<8} {:<8.2f} {:.0f}".format(raw, volts, raw / 65535 * 100))

        time.sleep_ms(10)         # update the LED 100 times per second
except KeyboardInterrupt:
    pass
finally:
    led.duty_u16(0)               # LED off when stopped
    led.deinit()
    print("Stopped.")
