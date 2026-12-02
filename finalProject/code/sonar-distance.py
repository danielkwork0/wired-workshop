# sonar-distance.py  -  Final project (Group 7) · step 1 (M1)  ·  HC-SR04 distance
# =============================================================================
# WHAT IT DOES
#   Pings the HC-SR04 at a fixed rate, turns each echo into a distance in cm,
#   rejects readings that can't be real, and prints one CSV line per ping.
#   Use it for the M1 ruler check: hold a flat target at 10 / 20 / 40 cm and
#   check the printed distance is within ±1 cm.
#
# HOW THE HC-SR04 WORKS
#   1. A 10 µs HIGH pulse on TRIG makes the sensor send an ultrasonic burst.
#   2. ECHO then goes HIGH for as long as the sound takes to go out and back.
#   3. distance_cm = echo_us * 0.0343 / 2   (speed of sound ≈ 343 m/s at 20 °C,
#      halved because the sound travels there and back)
#
# WIRING
#   HC-SR04 VCC  --- ESP32 5V
#   HC-SR04 GND  --- ESP32 GND
#   HC-SR04 TRIG ------------------- GPIO17
#   HC-SR04 ECHO --[ 1 kΩ ]--+------ GPIO18     (5 V echo divided to ≈3.3 V:
#                            |                   NEVER wire ECHO straight in)
#                         [ 2 kΩ ]
#                            |
#                           GND
#
# OUTPUT (CSV, paste into a file on the laptop)
#   timestamp_ms,distance_cm,<cm>        a good reading
#   timestamp_ms,rejected,<reason>       a reading thrown away (and why)
#
# PIN CONFIGURATION
TRIG_PIN = 17
ECHO_PIN = 18
# SETTINGS
PING_EVERY_MS = 100     # ≥60 ms so the last echo dies out before the next ping
ECHO_TIMEOUT_US = 30000 # ≈5 m round trip; longer than this means no echo came back
MIN_CM = 2              # the HC-SR04 can't see closer than ~2 cm
MAX_CM = 400            # ...or reliably further than ~4 m
SOUND_CM_PER_US = 0.0343
# =============================================================================

from machine import Pin, time_pulse_us
import time

trig = Pin(TRIG_PIN, Pin.OUT, value=0)
echo = Pin(ECHO_PIN, Pin.IN)


def ping_us():
    """Fire one ping and return the echo pulse width in µs (negative on timeout)."""
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    # -2: echo never went HIGH, -1: it went HIGH but never came back LOW
    return time_pulse_us(echo, 1, ECHO_TIMEOUT_US)


def read_cm():
    """Return (distance_cm, None) for a good reading or (None, reason) for a bad one."""
    us = ping_us()
    if us == -2:
        return None, "no_echo_start"
    if us == -1:
        return None, "timeout"
    cm = us * SOUND_CM_PER_US / 2
    if cm < MIN_CM:
        return None, "too_close"
    if cm > MAX_CM:
        return None, "too_far"
    return cm, None


def main():
    print("timestamp_ms,sensor,value")
    good = bad = 0
    next_ping = time.ticks_ms()
    try:
        while True:
            now = time.ticks_ms()
            if time.ticks_diff(now, next_ping) < 0:
                time.sleep_ms(1)
                continue
            next_ping = time.ticks_add(next_ping, PING_EVERY_MS)

            cm, reason = read_cm()
            if cm is None:
                bad += 1
                print("{},rejected,{}".format(now, reason))
            else:
                good += 1
                print("{},distance_cm,{:.1f}".format(now, cm))
    except KeyboardInterrupt:
        total = good + bad
        print("# stopped: {} pings, {} good, {} rejected ({:.0f}%)".format(
            total, good, bad, 100 * bad / total if total else 0))


main()
