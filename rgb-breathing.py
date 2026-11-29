# rgb-breathing.py  -  Day 1 extension  ·  breathing RGB with a speed knob
# =============================================================================
# WHAT IT DOES
#   The onboard RGB LED slowly "breathes" (fades in and out) while drifting
#   around the colour wheel. The potentiometer sets how fast it breathes.
#   Stop it with Ctrl-C in the REPL, or the MicroPico stop button.
#
# WIRING
#   Onboard RGB LED: nothing to wire (GPIO48)
#   Potentiometer: outer legs to 3.3 V and GND, wiper to GPIO9
#   No pot? It still runs - a floating input just gives a random-ish speed.
#
# PIN CONFIGURATION  ->  change these if your board is wired differently
RGB_PIN = 48
POT_PIN = 9
MAX_LEVEL = 60          # peak channel value, 0-255. 255 is blinding - stay low
FASTEST_BREATH_S = 1.0  # one full in-and-out breath with the knob at one end
SLOWEST_BREATH_S = 8.0  # ...and at the other end
BREATHS_PER_WHEEL = 6   # how many breaths it takes to drift through all colours
GAMMA = 2.2             # perceptual correction, see the note at the bottom
FRAME_MS = 20           # 50 updates per second is smooth to the eye
# =============================================================================

from machine import Pin, ADC
import neopixel
import math
import time

pixel = neopixel.NeoPixel(Pin(RGB_PIN), 1)
pot = ADC(Pin(POT_PIN))
pot.atten(ADC.ATTN_11DB)


def hue_to_rgb(hue):
    # hue 0-1 around the wheel: red -> yellow -> green -> cyan -> blue -> magenta
    sector = int(hue * 6) % 6
    f = hue * 6 - int(hue * 6)
    if sector == 0:
        return (1, f, 0)
    if sector == 1:
        return (1 - f, 1, 0)
    if sector == 2:
        return (0, 1, f)
    if sector == 3:
        return (0, 1 - f, 1)
    if sector == 4:
        return (f, 0, 1)
    return (1, 0, 1 - f)


print("Breathing on GPIO{}, knob on GPIO{}.  Ctrl-C to stop.".format(RGB_PIN, POT_PIN))

breath_phase = 0.0      # 0-1 through the current breath
hue = 0.0               # 0-1 around the colour wheel
last = time.ticks_ms()
last_print = last

try:
    while True:
        now = time.ticks_ms()
        dt = time.ticks_diff(now, last) / 1000
        last = now

        knob = pot.read_u16() / 65535
        breath_s = FASTEST_BREATH_S + knob * (SLOWEST_BREATH_S - FASTEST_BREATH_S)

        # Advancing a phase by dt (instead of computing from the clock) means
        # turning the knob changes speed smoothly without jumping mid-breath.
        breath_phase = (breath_phase + dt / breath_s) % 1
        hue = (hue + dt / (breath_s * BREATHS_PER_WHEEL)) % 1

        # Cosine gives a soft start and soft end: 0 -> 1 -> 0 over one breath.
        level = (1 - math.cos(2 * math.pi * breath_phase)) / 2
        level = level ** GAMMA

        r, g, b = hue_to_rgb(hue)
        pixel[0] = (int(r * level * MAX_LEVEL),
                    int(g * level * MAX_LEVEL),
                    int(b * level * MAX_LEVEL))
        pixel.write()

        if time.ticks_diff(now, last_print) > 500:
            print("breath {:.1f} s   hue {:.2f}".format(breath_s, hue))
            last_print = now

        time.sleep_ms(FRAME_MS)

except KeyboardInterrupt:
    pixel[0] = (0, 0, 0)
    pixel.write()
    print("stopped - LED off")

# -----------------------------------------------------------------------------
# WHY GAMMA
#   The eye responds roughly logarithmically to light (see the note at the end
#   of d1-08-pwm-brightness.py). A plain cosine looks like it sits "bright" for
#   most of the breath and snaps dark at the bottom. Raising the level to a
#   power > 1 spends more time at the dim end, which looks like an even fade.
#   Try GAMMA = 1.0 and compare.
# -----------------------------------------------------------------------------
